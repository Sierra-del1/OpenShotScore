from pathlib import Path
import sys
import unittest
import numpy as np
base = Path(__file__).resolve().parent
sys.path.insert(0, str(base))
from profile import contributions, profile, angle, auc, WEIGHTS, FEATURES
from fit_pilot import leave_one_player_out
from validate import WEIGHTS as EXPERT

class ProfileTests(unittest.TestCase):
    def test_limits(self):
        ref = profile(np.zeros((20,6)))
        self.assertEqual(contributions(np.zeros(6),ref)@WEIGHTS,100)
        self.assertAlmostEqual(contributions(ref[1],ref)@WEIGHTS,50.)
        self.assertTrue(np.all(contributions(np.ones(6),ref)<1))
        self.assertTrue(np.array_equal(WEIGHTS, list(EXPERT.values())))
        self.assertEqual(len(FEATURES),6)

    def test_invalid_coordinates(self):
        with self.assertRaises(ValueError):
            angle(np.zeros((1,57,3,3)))
        with self.assertRaises(ValueError):
            profile(np.full((20,6), np.nan))
        with self.assertRaises(ValueError):
            contributions(np.full(6,np.nan),profile(np.ones((20,6))))

    def test_ranking(self):
        self.assertEqual(auc([1,0], [1.,1.]),.5)
        self.assertEqual(auc([0,1], [0.,1.]),1.)
        self.assertTrue(np.isnan(auc([1,1], [1.,1.])))

    def test_held_out_labels_cannot_change_predictions(self):
        data = np.arange(72).reshape(12,6)
        people = np.repeat([1,2,3,4],3)
        labels = np.arange(12,dtype=float)
        first = leave_one_player_out(data,labels,people)
        labels[:3] += 34
        changed = leave_one_player_out(data,labels,people)
        self.assertTrue(np.array_equal(first[:3],changed[:3]))
        self.assertFalse(np.array_equal(first[3:],changed[3:]))
        with self.assertRaises(ValueError):
            leave_one_player_out(data[:6],labels[:6],people[:6])
