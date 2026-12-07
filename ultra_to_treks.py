import json
import argparse
from pathlib import Path
import subprocess
from io import StringIO
from Bio import AlignIO
from Bio.Seq import Seq


def get_arguments():
    parser = argparse.ArgumentParser(prog="Ultra2Treks", usage=None,
                                     description="Converts ULTRA output format to Treks output readable by ProGraphMSA.", formatter_class=argparse.ArgumentDefaultsHelpFormatter)

    required = parser.add_argument_group("Required")
    required.add_argument("-j", "--json", type=Path,
                          help="ULTRA json file to convert", required=True)
    required.add_argument("-o", "--outfile", type=Path,
                          help="Output file in Treks format", required=True)
    return parser.parse_args()


if __name__ == "__main__":
    args = get_arguments()
    treksout, lastseq = [], ""
    print("Processing repeats")
    for i, r in enumerate(json.load(open(args.json))["Repeats"]):
        cols = [int(x) for x in r["LogoNumbers"].split(",")]
        units, cur, prev = [], "", None
        for base, tb, col in zip(r["Sequence"], r["Traceback"], cols):
            if prev is not None and col < prev and tb != "I":
                units.append(cur)
                cur = ""
            cur += base
            prev = col
        units.append(cur)
        units = [s[:len(s) - len(s) % 3] for s in units]
        units = [str(Seq(s).translate()) for s in units]
        fasta = "".join(
            f">unit_{i}\n{unit}\n"
            for i, unit in enumerate(units)
        )
        unit_lens = [len(s) for s in units]
        print(unit_lens)
        result = subprocess.run(
            ["mafft", "--auto", "-"],
            input=fasta,
            capture_output=True,
            text=True,
            check=True
        )
        alignment = AlignIO.read(StringIO(result.stdout), "fasta")
        alignment = [str(s.seq) for s in alignment]

        if lastseq is not None and lastseq != r["SequenceName"]:
            treksout.append(f">{r["SequenceName"]}")
            lastseq = r["SequenceName"]
        treksout.append(f"Length: {int(r["Period"]/3)} residues - "
                        f"nb: {len(alignment)}  "
                        f"from {int(r["Start"]/3)+1} "
                        f"to {int((r["Start"] + r["Length"])/3)+1} - "
                        f"Psim:1.0 region Length:{int(r["Length"]/3)}")
        treksout.extend(alignment)
        treksout.append("**********************\n")
    print("Writing outfile")
    with open(args.outfile, "w") as ofile:
        ofile.writelines("\n".join(treksout))
