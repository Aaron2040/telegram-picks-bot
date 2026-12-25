from medir_ajuste import *
import re,zipfile
def build():
    z=read(OUT/'control.json')
    stats=list(csv.DictReader((OUT/'estadisticas.csv').open(encoding='utf-8-sig'),delimiter=';'))
    label=re.search(r'<strong class="wordmark".*?</strong>',(HERE.parents[2]/'webapp/lab/index.html').read_text(encoding='utf8'),re.S).group()
    src=(HERE/'informe_base.html').read_text(encoding='utf8')
    payload=json.dumps(dict(result=z,stats=stats),ensure_ascii=False,allow_nan=False).replace('<',r'\u003c')
    (HERE/'Comparacion.html').write_text(src.replace('__MARCA__',label).replace('__DATA__',payload),encoding='utf8')
    for tag,n,remaining in [('H',1320,120),('V2',1320,120),('EU',270,72)]:
        for etapa,num in [('terminados',n),('pendientes',remaining)]:
            r=list(csv.DictReader((OUT/f'{tag}_{etapa}.csv').open(encoding='utf-8-sig'),delimiter=';'))
            assert len(r)==num
            for row in r:
                assert (row['real']=='')==(etapa=='pendientes')
                for perfil in ('Base','Candidato','Progresiva'):
                    assert len(set(row[perfil+'_top3'].split(' / ')))==3
                    assert abs(sum(float(row[perfil+'_p_'+s]) for s in '1X2')-1)<1.e-9
            if etapa=='terminados':
                for k in ('Base','Candidato','Progresiva'):
                    m=z[tag]['perfiles'][k]['Total']
                    assert m['top3']==sum(row['real'] in row[k+'_top3'].split(' / ') for row in r)
                    def outcome(s):
                        x,y=map(int,s.split('-'))
                        return '1' if x>y else '2' if x<y else 'X'
                    assert m['signo']==sum(row[k+'_signo']==outcome(row['real']) for row in r)
        for p in ('Base','Prueba'):
            assert sum(int(x['n']) for x in stats if x['modelo']==tag and x['corte']=='Total' and x['perfil']==p)==n*20
    print('Archivos comprobados')
if __name__=='__main__':build()
