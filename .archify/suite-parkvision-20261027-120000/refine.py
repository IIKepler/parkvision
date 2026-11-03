from pathlib import Path
import json
base=Path(__file__).parent
def load(s):
 p=base/s/'candidate.json';return p,json.loads(p.read_text(encoding='utf-8'))
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
p,d=load('02-permanencia')
for n in d['nodes']:n['width']=160
write(p,d)
p,d=load('03-fallas-camara')
# Resolution is a branch from observation, independent of human acknowledgement.
d['edges']=[e for e in d['edges'] if e['from']!='ack']
d['edges'].append({'id':'classify-resolve','from':'classify','to':'resolve','label':'stalled recuperado','variant':'dashed','role':'branch'})
d['cards'][0]['items'][2]='Resolver stalled no exige reconocimiento previo: resultado posterior al aviso o trabajo fuera de queued/running.'
write(p,d)
p,d=load('06-modelo-datos')
positions={
'VideoSource':(40,60),'VideoAnalysis':(430,60),'DetectionFrame':(820,60),
'ParkingZone':(40,270),'ZoneEvaluation':(430,270),'PresenceAlert':(820,270),
'SimulationSession':(40,480),'Visit':(430,480),'VisitAlert':(820,480),
'ParkingPlayback':(40,690),'ParkingExpiry':(430,690),'ProcessingAlert':(820,690),
'EntryEvent':(40,900),'User':(430,900),'AuditEvent':(820,900),
'Installation':(40,1110),'VisionWorker':(430,1110),'LoginThrottle':(820,1110)}
for n in d['components']:n['pos']=list(positions[n['id']])
pairs=[('VideoSource','VideoAnalysis','1 : N'),('VideoAnalysis','DetectionFrame','1 : N'),('ParkingZone','ZoneEvaluation','1 : N'),('ZoneEvaluation','PresenceAlert','1 : N'),('SimulationSession','Visit','1 : N'),('Visit','VisitAlert','1 : 0..1'),('ParkingPlayback','ParkingExpiry','1 : N'),('User','AuditEvent','0..1 : N')]
d['connections']=[dict(id=a+'-'+b,**{'from':a,'to':b},label=l) for a,b,l in pairs]
d['cards'][0]['items']=['Selección de relaciones de dominio; inventario exhaustivo en relaciones-datos.md.','Vista lógica equivalente a ER; omite tablas internas de Django.','ParkingExpiry.zone_key es un número, no FK; snapshots de zonas en JSON.']
write(p,d)
