"""Diccionario PostgreSQL a partir del estado de migraciones; no conecta a la BD."""
from pathlib import Path
import csv, importlib.util, json, os, sys
ROOT=Path(__file__).resolve().parents[3]; OUT=ROOT/'docs/diagramas_archify'
sys.path.insert(0,str(ROOT));os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
import django
django.setup()
from django.utils.translation import deactivate_all
deactivate_all()
from django.apps import apps as runtime_apps
from django.db import connection
from django.db.migrations.loader import MigrationLoader
from django.db.migrations.autodetector import MigrationAutodetector
from django.db.migrations.state import ProjectState
from django.db.models import NOT_PROVIDED
loader=MigrationLoader(None); state=loader.project_state(); apps=state.apps
live={'LiveCamera','LiveParkingZone','LiveSession','LiveStay','LiveEvent','LiveExpiry','LiveMapPlacement','OperationalVisit','OperationalVisitExpiry','Installation','AuditEvent','User'}
old=ROOT/'docs/diagramas/revision-docente/fuentes/diccionario.py'
# Solo se reutiliza la lista literal de definiciones; no se ejecuta el generador anterior.
import ast
tree=ast.parse(old.read_text(encoding='utf-8')); descriptions={}
for node in ast.walk(tree):
    if isinstance(node,ast.Constant) and isinstance(node.value,str) and node.value.startswith('id Identificador'):
        descriptions=dict(line.split(' ',1) for line in node.value.splitlines())
descriptions.update(plate='Matrícula declarada manualmente; no proviene de reconocimiento de imagen.',phone='Teléfono declarado con acceso restringido.',declared_name='Nombre declarado por el operador.',due_at='Vencimiento administrativo calculado al registrar.',accessible='Clasificación accesible del plano, distinta de ocupación.')
result=[]; rows=[]
changes=MigrationAutodetector(state,ProjectState.from_apps(runtime_apps)).changes(graph=loader.graph)
mismatches=[{'app':key,'operations':[type(op).__name__ for migration in values for op in migration.operations]} for key,values in changes.items() if key in {'accounts','operations'}]
for model in sorted(apps.get_models(include_auto_created=True),key=lambda m:m._meta.db_table):
    opt=model._meta
    if opt.app_label not in {'operations','accounts'}:continue
    m={'model':opt.object_name,'table':opt.db_table,'scope':'vivo y soporte' if opt.object_name in live else 'histórico MP4' if opt.app_label=='operations' else 'autenticación','fields':[],'constraints':[repr(x) for x in opt.constraints],'unique_together':list(opt.unique_together)}
    for f in opt.local_fields:
        default='Sin default ORM'
        if f.default is not NOT_PROVIDED:default=getattr(f.default,'__name__',repr(f.default))
        elif 'AutoField' in f.get_internal_type():default='IDENTITY PostgreSQL'
        elif getattr(f,'auto_now_add',False):default='ORM: fecha de creación'
        elif getattr(f,'auto_now',False):default='ORM: fecha de guardado'
        fk=None
        if f.is_relation:fk={'table':f.target_field.model._meta.db_table,'column':f.target_field.column,'on_delete':getattr(f.remote_field.on_delete,'__name__',str(f.remote_field.on_delete))}
        item={'column':f.column,'name':f.name,'type':f.db_type(connection),'null':f.null,'size':getattr(f,'max_length',None),'pk':f.primary_key,'unique':f.unique,'default_orm':default,'foreign_key':fk,'choices':list(f.flatchoices) if f.choices else [],'meaning':descriptions.get(f.name,'Atributo del modelo '+opt.object_name+'.'),'blank_form':f.blank,'db_index':f.db_index}
        if opt.object_name=='LiveMapPlacement' and f.name in {'width','height','vertices','x','y'}:item['meaning']='Geometría esquemática del plano; no se usa como polígono de inferencia.'
        if opt.object_name=='LiveExpiry' and f.name=='stay':item['meaning']='Estancia observada que origina como máximo un vencimiento.'
        m['fields'].append(item)
        rows.append({'model':m['model'],'table':m['table'],'scope':m['scope'],**{k:(json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v) for k,v in item.items()}})
    result.append(m)
record={'source':'MigrationLoader(None).project_state; backend PostgreSQL, sin conexión SQL','leaves':loader.graph.leaf_nodes(),'models_vs_migrations_differences':mismatches,'models':result}
(OUT/'evidencia/diccionario.json').write_text(json.dumps(record,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
with (OUT/'diccionario_datos.csv').open('w',encoding='utf-8-sig',newline='') as stream:
    writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
text=['# Diccionario de datos de ParkVision','','Generado el 20-11-2026 desde los modelos y las migraciones locales hasta operations 0018 y accounts 0001. No se inspeccionó la base operativa ni se afirma que estas migraciones estén aplicadas. Los tipos corresponden al backend PostgreSQL. Los defaults son del ORM salvo IDENTITY; blank no significa NULL SQL.','',f'Diferencias modelo–migraciones detectadas: {mismatches or "ninguna en campos locales y restricciones declaradas"}.','','El esquema vivo no identifica al mismo vehículo a través de interrupciones. LiveEvent.zone_key es una referencia escalar histórica, sin FK. LiveSession.zones/states son instantáneas JSON, sin FK por cada clave. AuditEvent.details guarda claves de aviso y decisiones como JSON; no existe una FK de LiveExpiry a AuditEvent. OperationalVisit no tiene FK a cámara, zona, LiveStay ni seguimiento. Su matrícula es declarada manualmente. LiveMapPlacement.zone_id admite NULL y UNIQUE: una zona puede tener cero o una ubicación, y una ubicación independiente puede no tener zona.','','Los campos Positive* añaden la comprobación no negativa del backend. Las choices del ORM no crean por sí solas un CHECK SQL. Las FK del esquema se muestran separadas del comportamiento PROTECT del ORM. La migración 0002 incorpora el trigger append-only de auditoría.','']
def esc(v):return str(v).replace('|','\\|').replace('\n',' ')
for m in result:
    text += ['## '+m['model']+' — '+m['scope'],'',f"Tabla: `{m['table']}`.",'','| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |','|---|---|---|---|---|---|']
    for f in m['fields']:
        keys=[]
        if f['pk']:keys.append('PK')
        elif f['unique']:keys.append('UNIQUE')
        if f['foreign_key']:keys.append('FK → '+f['foreign_key']['table']+'.'+f['foreign_key']['column']+'; ORM '+f['foreign_key']['on_delete'])
        if f['choices']:keys.append('Choices ORM '+str(f['choices']))
        text.append('| '+' | '.join(esc(v) for v in [f['column'],f['type'],'Sí' if f['null'] else 'No',f['default_orm'],'; '.join(keys) or '—',f['meaning']])+' |')
    for c in m['constraints']:text+=['','Restricción: `'+c+'`.']
    for c in m['unique_together']:text+=['','UNIQUE conjunto: '+str(c)+'.']
    text+=['']
(OUT/'diccionario_datos.md').write_text('\n'.join(text),encoding='utf-8')
print(json.dumps({'tables':len(result),'fields':len(rows),'differences':mismatches},ensure_ascii=False))
