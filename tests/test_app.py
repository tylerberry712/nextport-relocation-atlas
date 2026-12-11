"""Integration test of the real app; no browser automation or network required."""
import unittest
from pathlib import Path
from streamlit.testing.v1 import AppTest

APP=Path(__file__).resolve().parents[1]/'app.py'
class AppTests(unittest.TestCase):
    def test_quiz_and_all_pages(self):
        a=AppTest.from_file(str(APP),default_timeout=30).run()
        self.assertEqual(len(a.exception),0)
        a.radio(key='q_money').set_value('Save aggressively')
        a.radio(key='q_career').set_value('Work remotely')
        a.radio(key='q_weekend').set_value('Things to do first')
        a.button(key='FormSubmitter:lifestyle_quiz-Draw my atlas ↗').click().run()
        self.assertEqual(len(a.exception),0)
        self.assertEqual(a.session_state['nav'],'Your atlas')
        self.assertEqual(a.slider(key='w_finance_density').value,0)
        self.assertEqual(a.slider(key='w_rent').value,45)
        a.multiselect(key='filter_states').set_value(['AR']).run()
        self.assertEqual(len(a.exception),0)
        a.number_input(key='rentcap').set_value(1).run()
        self.assertTrue(any('No counties' in x.value for x in a.warning))
        for page in ['Compare places','County fieldnotes','Decision lab','How this works']:
            a.radio(key='nav').set_value(page).run()
            self.assertEqual(len(a.exception),0,page)
        a.radio(key='nav').set_value('Compare places').run()
        a.selectbox(key='compare_a').set_value('72001').run()
        self.assertEqual(len(a.exception),0)
        self.assertTrue(any('Missing active' in x.value for x in a.caption))
        a.selectbox(key='compare_b').set_value('72001').run()
        self.assertEqual(len(a.exception),0)
        self.assertTrue(any('same place' in x.value for x in a.info))
    def test_all_zero_and_reset(self):
        a=AppTest.from_file(str(APP),default_timeout=30).run()
        for k in ['rent','employment_growth','finance_density','weather','recreation_density']:
            a.slider(key='w_'+k).set_value(0)
        a.run()
        self.assertEqual(len(a.exception),0)
        self.assertTrue(any('positive weight' in x.value for x in a.warning))
        next(b for b in a.button if b.label=='Reset to balanced').click().run()
        self.assertEqual(a.slider(key='w_rent').value,30)
        self.assertEqual(len(a.exception),0)

    def test_population_missing_can_be_ranked(self):
        a=AppTest.from_file(str(APP),default_timeout=30).run()
        a.radio(key='nav').set_value('Your atlas').run()
        for k in ['rent','finance_density','weather','recreation_density']:
            a.slider(key='w_'+k).set_value(0)
        a.selectbox(key='minpop').set_value(0)
        a.multiselect(key='filter_states').set_value(['PR']).run()
        self.assertEqual(len(a.exception),0)
        self.assertTrue(any('Population unavailable' in x.value for x in a.markdown))

    def test_decision_lab_and_pinned_route(self):
        a=AppTest.from_file(str(APP),default_timeout=30).run()
        a.radio(key='nav').set_value('Your atlas').run()
        a.button(key='pin_winner').click().run()
        self.assertEqual(len(a.session_state['pinned']),1)
        a.button(key='pin_winner').click().run()
        self.assertEqual(len(a.session_state['pinned']),1)
        a.radio(key='nav').set_value('County fieldnotes').run()
        a.button(key='pin_detail').click().run()
        self.assertEqual(len(a.session_state['pinned']),2)
        a.radio(key='nav').set_value('Decision lab').run()
        self.assertEqual(len(a.exception),0)
        a.slider(key='lab_multiplier').set_value(3.0).run()
        self.assertEqual(a.slider(key='w_rent').value,30)
        self.assertEqual(len(a.exception),0)
        a.multiselect(key='lab_states').set_value(['PR']).run()
        self.assertTrue(any('No eligible counties' in x.value for x in a.warning))
        a.button(key='clear_pins').click().run()
        self.assertEqual(a.session_state['pinned'],[])

    def test_chart_totals_match_ranked_values(self):
        import base64
        import numpy as np
        import plotly.io as pio
        a=AppTest.from_file(str(APP),default_timeout=30).run()
        a.radio(key='nav').set_value('Your atlas').run()
        self.assertEqual(len(a.exception),0)
        # Actual Plotly payload in the Streamlit output, independently compared
        # with the ranking dataframe shown to the visitor.
        chart=pio.from_json(a.get('plotly_chart')[1].proto.spec)
        sums=[0.0]*7
        for trace in chart.data:
            values=trace.x
            if isinstance(values,dict):values=np.frombuffer(base64.b64decode(values['bdata']),dtype=values['dtype'])
            for i,x in enumerate(values):sums[i]+=x
        rank_table=a.dataframe[0].value.head(7)
        for value,total in zip(rank_table['Fit / 100'],sums):self.assertAlmostEqual(value,total)

if __name__=='__main__':unittest.main()
