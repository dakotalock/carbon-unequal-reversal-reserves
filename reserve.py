"""Sharp reserve shortfall bounds from project marginal reversal probabilities."""
import argparse
from fractions import Fraction as Q
from itertools import accumulate
import json


def dot(a,b):
    return sum((x*y for x,y in zip(a,b)),Q(0))


def inverse(matrix):
    n=len(matrix)
    m=[list(row)+[Q(i==j) for j in range(n)] for i,row in enumerate(matrix)]
    for j in range(n):
        k=next(i for i in range(j,n) if m[i][j])
        m[j],m[k]=m[k],m[j]
        d=m[j][j]
        m[j]=[v/d for v in m[j]]
        for i in range(n):
            if i!=j and m[i][j]:
                d=m[i][j]
                m[i]=[u-d*v for u,v in zip(m[i],m[j])]
    return [r[n:] for r in m]


class Portfolio:
    def __init__(self, losses, probabilities):
        self.w,self.p=tuple(map(Q,losses)),tuple(map(Q,probabilities))
        n=len(self.w)
        if not 1<=n<=8 or len(self.p)!=n or any(w<0 for w in self.w) or any(
            not 0<=p<=1 for p in self.p
        ):
            raise ValueError("use 1 to 8 losses >= 0 with matching probabilities in [0,1]")
        self.columns=[(Q(1),*(Q(mask>>j&1) for j in range(n))) for mask in range(1<<n)]
        self.mass=[dot(c[1:],self.w) for c in self.columns]
        self.rhs=(Q(1),*self.p)
        order=sorted(range(n),key=lambda i:-self.p[i])
        self.start=list(accumulate((1<<i for i in order),initial=0))
        self.weights_ind=[]
        for c in self.columns:
            p=Q(1)
            for bit,q in zip(c[1:],self.p):
                p*=q if bit else 1-q
            self.weights_ind.append(p)

    def optimize(self, costs):
        # Feasible nested coupling, followed by exact primal simplex.
        B=self.start.copy()
        while True:
            inv=inverse(list(zip(*(self.columns[j] for j in B))))
            x=[dot(r,self.rhs) for r in inv]
            dual=[dot([costs[j] for j in B],col) for col in zip(*inv)]
            enter=next((j for j,c in enumerate(self.columns) if costs[j]>dot(dual,c)),None)
            if enter is None:
                return dict(probability=dot(dual,self.rhs),dual=dual,
                            states=[dict(reversed=[i for i,bit in enumerate(self.columns[j][1:]) if bit],
                                         probability=p) for j,p in zip(B,x) if p])
            d=[dot(r,self.columns[enter]) for r in inv]
            # Bland's tie-break rule avoids cycling at zero probabilities/ties.
            _,_,leave=min((v/u,B[i],i) for i,(v,u) in enumerate(zip(x,d)) if u>0)
            B[leave]=enter

    def audit(self, reserve, risk_limit=None):
        reserve=Q(reserve)
        if reserve<0:
            raise ValueError("reserve must be nonnegative")
        event=[int(x>reserve) for x in self.mass]
        low=self.optimize([-c for c in event])
        low["probability"]=-low["probability"]
        low["dual"]=[-v for v in low["dual"]]
        result=dict(reserve=reserve,minimum=low,maximum=self.optimize(event),
                    if_independent=dot(self.weights_ind,event),expected_loss=dot(self.w,self.p))
        if risk_limit is not None:
            alpha=Q(risk_limit)
            if not 0<=alpha<=1:
                raise ValueError("risk limit must lie in [0,1]")
            points=sorted(set(self.mass))
            lo,hi=0,len(points)-1
            while lo<hi:
                m=(lo+hi)//2
                q=self.optimize([int(x>points[m]) for x in self.mass])["probability"]
                if q<=alpha:
                    hi=m
                else:
                    lo=m+1
            result["minimum_robust_reserve"]=points[lo]
            result["risk_limit"]=alpha
        return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("path")
    args=p.parse_args()
    try:
        with open(args.path,encoding="utf-8") as f:
            data=json.load(f,parse_float=Q)
        out=Portfolio(data["losses"],data["probabilities"]).audit(
            data["reserve"],data.get("risk_limit"))
        print(json.dumps(out,default=str,indent=2))
    except (OSError,TypeError,KeyError,ValueError,ZeroDivisionError) as exc:
        p.error(str(exc))


if __name__=="__main__":
    main()
