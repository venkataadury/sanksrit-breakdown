#!/usr/bin/env python3
import numpy as np
import os,sys
from memory_data import *

FILES=["data/"+str(f) for f in os.listdir("data/") if f.endswith(".md")]
kb=KnowledgeBase()
for f in FILES: kb.loadFile(f)
print(len(kb),"words read")

semityped=input("Enter half a word: ")
k,v=kb.autocomplete(semityped)
if not len(k): print("No suggestions!")
else:
    print("Suggestions:")
    for w in k: print("\t",w)
