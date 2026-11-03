# Relaciones de datos

Origen: instantánea local `d0e3dfdb80b1815dd106746fea17a226fd12675d`. Cardinalidad escrita desde padre hacia hijos; FK nullable permite cero padre para el hijo. Se omiten tablas internas heredadas de Django.

| Hijo.campo | Padre | Relación | Nulo | on_delete | Fuente |
|---|---|---|---|---|---|
| AuditEvent.actor | User | 1 → 0..N | True | models.PROTECT | operations/models.py:56 |
| AuditEvent.subject | User | 1 → 0..N | True | models.PROTECT | operations/models.py:64 |
| VideoSource.created_by | User | 1 → 0..N | False | models.PROTECT | operations/models.py:98 |
| VideoAnalysis.source | VideoSource | 1 → 0..N | False | models.CASCADE | operations/models.py:116 |
| VideoAnalysis.requested_by | User | 1 → 0..N | True | models.PROTECT | operations/models.py:117 |
| DetectionFrame.analysis | VideoAnalysis | 1 → 0..N | False | models.CASCADE | operations/models.py:154 |
| ParkingZone.source | VideoSource | 1 → 0..N | False | models.PROTECT | operations/models.py:178 |
| ZoneEvaluation.zone | ParkingZone | 1 → 0..N | False | models.PROTECT | operations/models.py:232 |
| ZoneEvaluation.analysis | VideoAnalysis | 1 → 0..N | False | models.PROTECT | operations/models.py:233 |
| PresenceAlert.evaluation | ZoneEvaluation | 1 → 0..N | False | models.PROTECT | operations/models.py:265 |
| PresenceAlert.reviewed_by | User | 1 → 0..N | True | models.PROTECT | operations/models.py:270 |
| ProcessingAlert.analysis | VideoAnalysis | 1 → 0..N | False | models.PROTECT | operations/models.py:304 |
| ProcessingAlert.acknowledged_by | User | 1 → 0..N | True | models.PROTECT | operations/models.py:310 |
| EntryEvent.evaluation | ZoneEvaluation | 1 → 0..N | False | models.PROTECT | operations/models.py:322 |
| SimulationSession.analysis | VideoAnalysis | 1 → 0..N | False | models.PROTECT | operations/models.py:345 |
| SimulationSession.evaluations | ZoneEvaluation | N ↔ N | False | tabla intermedia | operations/models.py:346 |
| SimulationSession.created_by | User | 1 → 0..N | False | models.PROTECT | operations/models.py:347 |
| Visit.session | SimulationSession | 1 → 0..N | False | models.PROTECT | operations/models.py:370 |
| Visit.entry | EntryEvent | 1 → 0..N | False | models.PROTECT | operations/models.py:371 |
| Visit.registered_by | User | 1 → 0..N | False | models.PROTECT | operations/models.py:374 |
| Visit.closed_by | User | 1 → 0..N | True | models.PROTECT | operations/models.py:380 |
| VisitAlert.visit | Visit | 1 → 0..1 | False | models.PROTECT | operations/models.py:407 |
| VisitAlert.acknowledged_by | User | 1 → 0..N | True | models.PROTECT | operations/models.py:411 |
| ParkingPlayback.source | VideoSource | 1 → 0..N | False | models.CASCADE | operations/models.py:422 |
| ParkingPlayback.analysis | VideoAnalysis | 1 → 0..N | True | models.SET_NULL | operations/models.py:423 |
| ParkingPlayback.created_by | User | 1 → 0..N | False | models.PROTECT | operations/models.py:424 |
| ParkingExpiry.playback | ParkingPlayback | 1 → 0..N | False | models.CASCADE | operations/models.py:440 |
| ParkingExpiry.acknowledged_by | User | 1 → 0..N | True | models.PROTECT | operations/models.py:448 |