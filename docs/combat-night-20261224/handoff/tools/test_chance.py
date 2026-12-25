"""Tiny exact examples for a local adapter. No engine or policy execution."""
from itertools import combinations, permutations
from fractions import Fraction as F
from collections import Counter
from math import comb
from unittest import TestCase, main

class ChanceExamples(TestCase):
    def test_choice_after_reveal(self):
        # Each row is one observable hand. Columns are two legal continuations.
        values=[(90,40),(30,80)]
        after=sum(map(max,values))/2
        before=max(map(sum,zip(*values)))/2
        self.assertEqual((after,before),(85,60))

    def test_observational_alias(self):
        # Two hidden worlds with one common observed hand. Must take one action.
        hidden=[(1,0),(0,1)]
        self.assertEqual(max(map(sum,zip(*hidden)))/2,0.5)
        # The value 1 would be a leak of the next unknown outcome.

    def test_without_replacement(self):
        # 2 relevant cards and 8 placeholders. Identities retain multiplicity.
        counts=Counter(sum(x<2 for x in hand) for hand in combinations(range(10),2))
        self.assertEqual(counts,{0:28,1:16,2:1})
        self.assertEqual(F(counts[1]+counts[2],comb(10,2)),F(17,45))

    def test_pair_missed_by_singletons(self):
        payoff=lambda hand:int('a' in hand and 'b' in hand)
        deck='abxy'
        self.assertFalse(any(payoff(x) for x in deck))
        self.assertEqual(F(sum(map(payoff,combinations(deck,2))),6),F(1,6))

    def test_blind_draw_and_posterior(self):
        # a,a = attacks. One blind draw before a hand of five, no reshuffle.
        deck='aaddxx'
        all_orders=list(permutations(deck))
        self.assertEqual(Counter(p[:5].count('a') for p in all_orders),
                         Counter(p[1:].count('a') for p in all_orders))
        self.assertEqual({p[1:].count('a') for p in all_orders if p[0]=='a'},{1})
        self.assertEqual({p[1:].count('a') for p in all_orders if p[0]=='x'},{2})

if __name__=='__main__':
    main()
