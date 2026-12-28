"""CLI pequena (fixture). O manual antigo ainda abre, porém descreve outra interface."""
import argparse
import json
import sys

parser = argparse.ArgumentParser()
parser.add_argument("--campo", required=True)
args = parser.parse_args()
material = json.load(sys.stdin)
print(material[args.campo])
