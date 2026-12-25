"""IDs del atlas de la Mini App. Los clubes se agrupan por asociación UEFA."""
import json
from pathlib import Path
from collections import defaultdict

# Los índices 269 a 271 separan la parte del Reino Unido que no es Inglaterra.
GRUPOS={
'Europa':'''ENG1 ESP2 ITA3 GER4 FRA5 NED6 POR7 BEL8 TUR9 DEN10 CYP18 ISR21 UKR44 BLR45 KAZ52 LTU54 RUS58 CZE59
EST61 LVA62 NOR63 SWE64 FIN65 LUX68 GEO71 MKD72 ALB73 AZE74 KOS75 ARM80 ROU84 HUN85 SVK86 POL87 IRL88 GRE90
AUT99 SUI102 LIE105 SRB107 CRO113 SVN114 BUL120 SMR122 AND139 MNE141 BIH142 MDA152 GIB164 ISL202 MLT233 FRO238
SCO269 WAL270 NIR271''',
'América del Norte':'''CRC39 NCA40 SMA48 SMN49 HAI123 DOM124 SLV127 GUA128 CUB145 HON146 USA165 CAN166 MEX167 BLZ168
PAN169 CUW195 ARU196 BAH197 TRI209 GRN210 VIN211 BRB212 LCA213 DMA214 SKN218 USVI219 PUR221 AIA222 BVI223 JAM224
CAY225 BER226 MTQ272 BOE273''',
'América del Sur':'CHI13 BOL14 PER15 ARG16 SUR33 GUY34 BRA55 URU56 ECU147 COL148 PAR149 VEN170',
'África':'''ETH24 KEN27 MWI28 TAN29 MAR37 COD42 NAM46 RSA47 LBY82 TUN83 ZAM91 SLE92 GUI93 LBR94 CTA95
CIV106 MLI108 SEN109 NGA110 BEN111 ANG112 BOT117 ZIM118 ALG132 MOZ133 SWZ134 BDI135 RWA136 UGA143 LES156 CMR157
GAB158 NIG159 BKA160 TOG161 GHA162 EGY172 MTN174 EQG175 GAM176 MAD192 SEY206 MRI229 COM230 STP231 CPV232''',
'Asia':'''IDN11 MAS12 IND19 CHN20 PLE22 LIB23 SYR30 KOR35 OMA50 UZB51 TJK53 MGL57 VIE66 CAM67 UAE69 KGZ79
IRQ100 IRN103 QAT115 KSA116 PAK119 THA121 KUW126 MYA137 BAN138 AFG140 JOR154 YEM173 HKG177 PHI193 SRI194 TPE199
JPN200 SIN241 MDV249 BHR260 MAC264 BHU43''',
'Oceanía':'PNG171 AUS187 FIJ189 NZL190 NCD191 TAH204 COK243 SOL247 VAN254 ASA256'
}
# Orden de la instantánea verificada. Al leerla se guarda la correspondencia por ID estable.
ASOCIACIONES={
'champions': 'ESP ESP FRA ITA ESP GER ENG POR ENG ENG ENG TUR ITA POR BEL ESP TUR GER ESP ENG UKR AUT GER NOR ITA GER FRA NOR ITA FRA NED CZE GRE NED AZE SVK',
'europa': 'ITA GER POR ENG HUN NED BEL NED GRE GER TUR AUT ENG ITA BEL CZE FRA FRA SCO ESP BUL ENG CRO FRA POR SVN CYP GRE POL POL CZE ESP AUT NOR ISR ARM',
'conference': 'FRA GER ITA SUI BEL ENG TUR NED DEN DEN SRB BEL GRE POR ROU NOR NED DEN DEN CZE ALB BUL ESP SCO SWE CRO LVA KAZ GEO AND CYP SUI BIH LTU GIB FIN'
}
def catalogo(copas):
    atlas=(Path(__file__).resolve().parents[2]/'webapp/lab/flags.js').read_text(encoding='utf8')
    names=json.loads(atlas.split('countryNames = ')[1].split(';')[0])
    assert len(names)==269
    names[48]='Sint Maarten'
    names[49]='San Martín'
    names.extend(['Escocia','Gales','Irlanda del Norte','Martinica','Bonaire'])
    key={item.rstrip('0123456789'):(int(item.lstrip('ABCDEFGHIJKLMNOPQRSTUVWXYZ')),continente)
         for continente,items in GRUPOS.items() for item in items.split()}
    indices=Path(__file__).with_name('clubes_uefa.json')
    if not indices.exists():
        byid={t['id']:code for l in ASOCIACIONES for t,code in zip(copas[l]['tabla'],ASOCIACIONES[l].split(),strict=True)}
        assert len(byid)==108
        indices.write_text(json.dumps(byid,indent=2),encoding='utf8')
    byid=json.loads(indices.read_text(encoding='utf8'))
    countries=defaultdict(set)
    for liga,group in copas.items():
        for game in group['partidos']:
            if liga!='amistosos':game['paises']=[byid[str(i)] for i in game['ids']]
            for p in game['paises']:countries[p].add(liga)
    assert not countries.keys()-key.keys(),countries.keys()-key.keys()
    return {code:dict(id=key[code][0],grupo=key[code][1],nombre=names[key[code][0]],torneos=sorted(nameset))
            for code,nameset in sorted(countries.items())}
