import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import unittest
import numpy as np
import pandas as pd
from scoring import *

class ScoringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=pd.read_csv(Path(__file__).resolve().parents[1]/'data/counties.csv',dtype={'GEOID':str})
    def test_directions_and_ties(self):
        self.assertEqual(desirability(pd.Series([10,20,30])).tolist(),[0,50,100])
        self.assertEqual(desirability(pd.Series([10,20,30]),False).tolist(),[100,50,0])
        self.assertEqual(desirability(pd.Series([10,10,30])).tolist(),[25,25,100])
        self.assertEqual(desirability(pd.Series([2,2])).tolist(),[50,50])
        self.assertEqual(desirability(pd.Series([5])).tolist(),[50])
        self.assertTrue(desirability(pd.Series([np.nan])).isna().all())
    def test_invalid_weights(self):
        for val in [0,-1,np.inf,np.nan]:
            with self.assertRaises(ValueError):score_counties(self.data,{k:val for k in FACTORS})
    def test_missing_inactive_and_eligibility(self):
        d=self.data.copy();d.loc[0,'rent']=np.nan
        s,_=score_counties(d,DEFAULT_WEIGHTS)
        self.assertFalse(s.iloc[0].eligible)
        w={k:0 for k in FACTORS};w['employment_growth']=1
        s,_=score_counties(d,w)
        self.assertTrue(s.iloc[0].eligible)
        self.assertEqual(s.iloc[0].rent_points,0)
        self.assertAlmostEqual(s.iloc[0].fit,s.iloc[0].employment_growth_score)
    def test_manual_scores(self):
        s,w=score_counties(self.data,DEFAULT_WEIGHTS)
        for key in ['05007','05143']:
            r=s[s.GEOID.eq(key)].iloc[0]
            total=0
            for k in FACTORS:
                v=s[k].dropna()
                favorable=(v>r[k]).sum() if k=='rent' else (v<r[k]).sum()
                tied=(v==r[k]).sum()
                expected=100*(favorable+(tied-1)/2)/(len(v)-1)
                self.assertAlmostEqual(expected,r[k+'_score'])
                total+=expected*DEFAULT_WEIGHTS[k]/sum(DEFAULT_WEIGHTS.values())
            self.assertAlmostEqual(total,r.fit)
    def test_filters_keep_scores_and_rank(self):
        s,_=score_counties(self.data,DEFAULT_WEIGHTS)
        v=rank_view(s,['AR'],25000)
        self.assertTrue(v.USPS.eq('AR').all())
        self.assertTrue(v.fit.is_monotonic_decreasing)
        self.assertTrue(v.POPESTIMATE2024.ge(25000).all())
        self.assertEqual(v.iloc[0].selected_rank,1)
        pd.testing.assert_series_equal(v.set_index('GEOID').fit,s.set_index('GEOID').loc[v.GEOID,'fit'])
        self.assertTrue(rank_view(s,['ZZ']).empty)
        self.assertTrue(rank_view(s,max_rent=1).empty)
    def test_temperature_bounds_and_missing(self):
        d=self.data.head(3).copy()
        d.loc[d.index[0],TEMPS]=50
        d.loc[d.index[1],TEMPS]=80
        d.loc[d.index[2],TEMPS[0]]=np.nan
        s,_=score_counties(d,DEFAULT_WEIGHTS,(50,80))
        self.assertEqual(s.weather.iloc[:2].tolist(),[12,12])
        self.assertTrue(pd.isna(s.weather.iloc[2]))
        with self.assertRaises(ValueError):score_counties(d,DEFAULT_WEIGHTS,(80,50))
    def test_quiz_mapping(self):
        for money in ['Save aggressively','Keep a balance','Pay more for place']:
            for career in ['Build a finance career','Explore any career','Work remotely']:
                for weekend in ['Mild weather first','Things to do first','A little of both']:
                    w=quiz_weights(money,career,weekend)
                    self.assertEqual(set(w),set(FACTORS));self.assertGreater(sum(w.values()),0)
        w=quiz_weights('Save aggressively','Work remotely','Things to do first')
        self.assertEqual(w,dict(zip(FACTORS,[45,10,0,10,35])))
    def test_real_data_controls(self):
        d=self.data
        self.assertEqual(len(d),3222);self.assertTrue(d.GEOID.is_unique)
        self.assertTrue(d.GEOID.str.fullmatch(r'\d{5}').all())
        self.assertEqual(d.POPESTIMATE2024.sum(),340110988)
        self.assertEqual(d.rent.notna().sum(),1358)
        self.assertEqual(d.loc[d.GEOID.eq('05007'),'rent'].round(2).iloc[0],1607.48)
        s,_=score_counties(d,DEFAULT_WEIGHTS)
        self.assertEqual(s.eligible.sum(),1338)
        self.assertTrue(s.loc[s.eligible,'fit'].between(0,100).all())
        self.assertTrue(s[s.eligible].GEOID.is_unique)

    def test_sensitivity_keeps_data_and_eligibility_fixed(self):
        original=DEFAULT_WEIGHTS.copy()
        before,after,comparison,adjusted=sensitivity_analysis(self.data,original,(50,80),'rent',2,['AR'],25000)
        self.assertEqual(original,DEFAULT_WEIGHTS)
        self.assertEqual(adjusted['rent'],60)
        self.assertEqual(set(before.GEOID),set(after.GEOID))
        for k in FACTORS:
            pd.testing.assert_series_equal(before.set_index('GEOID')[k+'_score'].sort_index(),after.set_index('GEOID')[k+'_score'].sort_index())
        expected,_,_,_=sensitivity_analysis(self.data,original,(50,80),'rent',1,['AR'],25000)
        pd.testing.assert_frame_equal(before,expected)
        self.assertEqual(len(comparison),len(before))
        zero=original.copy();zero['rent']=0
        with self.assertRaises(ValueError):sensitivity_analysis(self.data,zero,(50,80),'rent',2)
        with self.assertRaises(ValueError):sensitivity_analysis(self.data,original,(50,80),'rent',0)

    def test_orbit_uses_actual_percentages(self):
        from design import orbit,hero_markup
        mark=orbit(dict(zip(FACTORS,[45,10,0,10,35])))
        for val in ['45.0%','10.0%','0.0%','35.0%']:self.assertIn(val,mark)
        self.assertIn('stroke-dasharray',mark)
        self.assertIn('role="img"',mark)

if __name__=='__main__':unittest.main()
