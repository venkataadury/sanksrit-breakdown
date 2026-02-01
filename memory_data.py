#!/usr/bin/env python3
import numpy as np
import os,sys

class SearchableDB:
    def __init__(self,maxsug=3):
        self.data=dict()
        self.ms=maxsug

    def getData(self): return self.data
    def getDataFor(self,k,deflt=""):
        if k in self.data: return self.data[k]
        else: return deflt
    def suggest(self,incomplete_word):
        suggestions=[]
        for k in self.data:
            if k.startswith(incomplete_word): suggestions.append(k)
            if len(suggestions)>self.ms: return [],[]
        return suggestions,[self.data[k] for k in suggestions]
    def addWord(self,w,autocomp_string):
        if w in self.data and self.data[w]!=autocomp_string:
            print("[WARN]: Word repeated twice (or more) and mismatched!")
        self.data[w]=autocomp_string
    def __len__(self): return len(self.data)

class KnowledgeBase:
    def __init__(self,mdfile=None):
        # Uses markdown to read and convert
        #self.file=mdfile
        self.words=SearchableDB()
        if mdfile is not None: self.loadFile(mdfile)

    def __len__(self): return len(self.words)
    def autocomplete(self,typed): return self.words.suggest(typed)
    def __getitem__(self,k): return self.words.getDataFor(k)

    def loadFile(self,fname):
        fl=open(fname,"r")
        read_words=False
        for l in fl:
            l=l.strip()
            if not len(l): continue
            if l.startswith("#"):
                if "पदपरि" in l: read_words=True
                else: read_words=False
                continue
            if not read_words: continue
            l=l.split("|")
            if len(l)<2:
                print(f"[WARN]: Line had wrong format: '{"|".join(l)}'")
                continue
            self.words.addWord(l[0].strip(),[w.strip() for w in l[1:]])
        fl.close()
