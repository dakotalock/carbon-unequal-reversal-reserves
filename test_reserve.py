from fractions import Fraction as Q
from random import Random
from unittest import TestCase

from reserve import Portfolio


class TestPortfolio(TestCase):
    def test_example(self):
        r=Portfolio([8,5,3],[".05",".1",".1"]).audit(7,".1")
        self.assertEqual(r["minimum"]["probability"],Q(1,20))
        self.assertEqual(r["maximum"]["probability"],Q(3,20))
        self.assertEqual(r["if_independent"],Q(119,2000))
        self.assertEqual(r["expected_loss"],Q(6,5))
        self.assertEqual(r["minimum_robust_reserve"],8)

    def test_two_event_closed_forms(self):
        for a in range(6):
            for b in range(6):
                p,q=Q(a,5),Q(b,5)
                model=Portfolio([2,3],[p,q])
                joint=model.audit(3)
                union=model.audit(0)
                self.assertEqual(joint["minimum"]["probability"],max(0,p+q-1))
                self.assertEqual(joint["maximum"]["probability"],min(p,q))
                self.assertEqual(union["minimum"]["probability"],max(p,q))
                self.assertEqual(union["maximum"]["probability"],min(1,p+q))

    def test_exact_reserve_breakpoint(self):
        m=Portfolio(["1/3","1/3"],[1,1])
        q=m.audit("1/3",0)
        self.assertEqual(q["maximum"]["probability"],1)
        self.assertEqual(q["minimum_robust_reserve"],Q(2,3))
        self.assertEqual(m.audit("2/3")["maximum"]["probability"],0)

    def test_zero_losses(self):
        m=Portfolio([0,0],["1/2",1])
        self.assertEqual(m.audit(0,0)["minimum_robust_reserve"],0)
        self.assertEqual(m.audit(0)["maximum"]["probability"],0)

    def test_random_primal_and_dual_certificates(self):
        rng=Random(33)
        for _ in range(80):
            n=rng.randint(1,5)
            w=[rng.randint(0,9) for _ in range(n)]
            p=[Q(rng.randint(0,9),9) for _ in range(n)]
            reserve=rng.randint(0,sum(w))
            r=Portfolio(w,p).audit(reserve)
            for side in ("minimum","maximum"):
                v=r[side]
                s=v["states"]
                self.assertTrue(all(z["probability"]>0 for z in s))
                self.assertEqual(sum(z["probability"] for z in s),1)
                for i,pi in enumerate(p):
                    self.assertEqual(sum(z["probability"] for z in s if i in z["reversed"]),pi)
                exact=sum(z["probability"] for z in s if sum(w[i] for i in z["reversed"])>reserve)
                self.assertEqual(exact,v["probability"])
                d=v["dual"]
                self.assertEqual(d[0]+sum(u*q for u,q in zip(d[1:],p)),exact)
                for mask in range(1<<n):
                    ids=[i for i in range(n) if mask&(1<<i)]
                    affine=d[0]+sum(d[i+1] for i in ids)
                    event=int(sum(w[i] for i in ids)>reserve)
                    if side=="minimum":
                        self.assertLessEqual(affine,event)
                    else:
                        self.assertGreaterEqual(affine,event)
            self.assertLessEqual(r["minimum"]["probability"],r["if_independent"])
            self.assertLessEqual(r["if_independent"],r["maximum"]["probability"])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            Portfolio([1],[2])
