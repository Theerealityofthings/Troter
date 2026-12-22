import json, re, sys
U=19.05
top=[13.02,29.02,46.02,63.02,80.02,97.02]; home=[6.52,21.52,37.52,54.52,71.52,88.52]
Y={0:-2.0,1:13.0,2:28.0}; C=110.0
def row(xs,y):
    L=[[round(x/U,4),round(y/U,4)] for x in xs]
    R=[[round((2*C-x)/U,4),round(y/U,4)] for x in reversed(xs)]
    return L+R
thumbsL=[[62.086,44.685],[76.575,48.567],[91.064,52.449]]
def tp(side):
    pts=thumbsL if side==0 else [[2*C-x,y] for x,y in reversed(thumbsL)]
    return [[round(x/U,4),round(y/U,4)] for x,y in pts]
def layout(rows, thumbs3):
    # thumbs3: [[3 tokens left, physical order], [3 tokens right]]; 'skip' = empty
    thumbs=[" ".join(t) for t in thumbs3]
    tphys=[tp(0),tp(1)]
    return {
      "layout":{"fingers":rows,"thumbs":thumbs},
      "fingermap":["0 1 2 3 3 3 6 6 6 7 8 9","0 0 1 2 3 3 6 6 7 8 9 9","0 1 2 3 3 3 6 6 6 7 8 9"],
      "altFingermap":["- 0 1 2 - - - - 7 8 9 -","- - - - - - - - - - - -","- 0 1 2 - - - - 7 8 9 -"],
      "board":{"isRowStaggered":True,"rowOrColumnStagger":[0,0,0]},
      "physical":[row(top,Y[0]),row(home,Y[1]),row(top,Y[2])],
      "thumbPhysical":tphys,
    }
if __name__=="__main__":
    rows=["q w e r t / y u i o p ;",
          "! a s d f g h j k l ' :",
          "z x c v b - n m , . ? \""]
    pass
