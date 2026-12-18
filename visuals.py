"""Plot definitions shared by the researcher workspace and the report."""
from collections import Counter

PURPLE, TEAL = '#7450CC', '#107F70'
SCALE = ['Very unclear / Sangat tidak jelas', 'Unclear / Tidak jelas',
         'Moderately clear / Sederhana jelas', 'Clear / Jelas', 'Very clear / Sangat jelas']

def charts(d):
    out = {}
    def add(key, title, labels, series, unit, limit=None):
        if any(x is not None for _, values in series for x in values):
            out[key] = title, labels, series, unit, limit
    def paired(key, title, rows, a, b, unit, limit=None):
        add(key, title, [r.get('name') if 'id' not in r else f"S{r['id']:02d}" for r in rows],
            [('Original', [r[a] for r in rows]), ('Improved', [r[b] for r in rows])], unit, limit)
    if not d['n']:
        return out
    paired('accuracy','Correct answers',d['signs'],'a','b','%',100)
    paired('clarity','Clarity / Kejelasan · ratings 4 or 5',d['signs'],'ca','cb','%',100)
    paired('time','Mean time to first answer',d['signs'],'timeA','timeB','s')
    paired('erg','Ergonomic ratings',d['erg'],'a','b','/ 5',5)
    for k, title in zip(('q2','q3','q4','q126'),('Age group','Education','Driving experience','Preferred design')):
        rows=d['dist'][k]
        add(k,title,[v['name'].split(' / ')[0] for v in rows],[('Share',[v['percent'] for v in rows])],'%',100)
    add('pilot','Pilot feedback',[v['name'] for v in d['feedback']],[('Mean',[v['mean'] for v in d['feedback']])],'/ 5',5)
    add('alpha','Clarity reliability',['Original','Improved'],[('Cronbach alpha',d['alpha'])],'alpha',1)
    age=d['anova']['groups']
    add('age','Mean accuracy gain by age',[v['name'].split(' / ')[0] for v in age],[('Improved minus original',[v['mean'] for v in age])],'pp')
    mc=d['mcnemar']
    add('changes','Changes in comprehension',[f"S{x['id']:02d}" for x in mc],
        [('Wrong to correct',[x['gain'] for x in mc]),('Correct to wrong',[x['loss'] for x in mc])],'people')
    counts=Counter(x['priority'] for x in d['signs'])
    add('review','Review priority',['High','Review','Monitor'],[('Original signs',[counts[k] for k in ('High','Review','Monitor')])],'signs',30)
    series=[]
    for label,start in [('Original',6),('Improved',66)]:
        votes=Counter(int(r['answers'][f'q{i}']) for r in d['rows'] for i in range(start,start+60,2))
        series.append((label,[100*votes[i]/(30*d['n']) for i in range(5)]))
    add('ratings','Clarity / Kejelasan · all ratings',[f"{i+1} {v.split(' / ')[0]}" for i,v in enumerate(SCALE)],series,'%',100)
    return out

def plot(data, key):
    import streamlit as st
    import plotly.graph_objects as go
    if key not in data:
        return
    title, labels, series, unit, limit=data[key]
    fig=go.Figure()
    for (name,values),color in zip(series,(PURPLE,TEAL)):
        def display(v):
            if v is None:return ''
            if unit=='alpha':return f'{v:.3f}'
            if unit in ('people','signs'):return str(int(v))
            return f'{v:.1f}'+('' if unit=='%' else ' ')+unit
        fig.add_bar(text=[display(v) for v in values],textposition='outside',
                    cliponaxis=False,constraintext='none',textfont=dict(size=12,color='#302450'),name=name,y=labels,x=values,orientation='h',marker_color=color,
                    hovertemplate='%{y} · %{x:.3g} '+unit+'<extra>'+name+'</extra>')
    fig.update_layout(height=max(265,len(labels)*(49 if len(series)>1 else 34)+128),barmode='group',
        showlegend=len(series)>1,legend=dict(orientation='h',y=1.06),
        paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(255,255,255,.72)',
        margin=dict(t=40,l=8,r=79,b=45),yaxis=dict(autorange='reversed',type='category',automargin=True),
        xaxis=dict(title=unit,rangemode='tozero',range=[0,limit] if limit and key!='alpha' else None,zeroline=True))
    st.markdown('#### '+title)
    st.plotly_chart(fig,width='stretch',key='plot_'+key)
