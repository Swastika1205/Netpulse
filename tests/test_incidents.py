from app.incidents import IncidentState, IncidentStatus, transition

def test_incident_opens_after_threshold():
    s=IncidentState(); transition(s,False); assert s.status == IncidentStatus.RESOLVED
    transition(s,False); assert s.status == IncidentStatus.OPEN

def test_recovery_resolves():
    s=IncidentState(); transition(s,False); transition(s,False); transition(s,True)
    assert s.status == IncidentStatus.RESOLVED and s.consecutive_failures == 0
