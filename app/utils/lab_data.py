"""Simulated data for the network labs. Every address is private or reserved for documentation (RFC 5737), and every name ends in .example."""
from collections import Counter
from datetime import datetime, timedelta

SEVERITY = {'info': 'info', 'warning': 'warning', 'critical': 'danger', 'low': 'success', 'medium': 'warning', 'high': 'danger'}
ACTION = {'ALLOW': 'success', 'DENY': 'danger', 'LOG': 'info'}
ATTACKS = {
    'port_scan': ('Port scan', 'warning', 'Medium', 'One host trying many ports in turn'),
    'data_exfiltration': ('Data exfiltration', 'danger', 'High', 'Unusually large upload to an outside address'),
    'ddos': ('DDoS', 'danger', 'High', 'A flood of requests to the web server'),
    'malware_c2': ('Malware C2', 'danger', 'High', 'Regular check-ins with an unknown server'),
}


# ---- Secure DNS

SECURE_DNS = {
    'test_query': {'domain': 'example.com', 'record_type': 'A', 'response_time': 24, 'result': '192.0.2.10'},
    'dnssec_info': {
        'domain': 'example.com', 'enabled': True, 'ds_record': '31589 13 2 (simulated)',
        'dnskey': '257 3 13 c2ltdWxhdGVkLWtleS1mb3ItdGVhY2hpbmctb25seS1ub3QtcmVhbA==',
        'algorithm': 'ECDSA P-256 with SHA-256 (13)', 'key_length': 256,
        'validation_chain': [
            {'valid': True, 'description': 'The root zone key signs the .com DS record'},
            {'valid': True, 'description': 'The .com key signs the example.com DS record'},
            {'valid': True, 'description': 'The example.com key signs its own records'},
            {'valid': True, 'description': 'The signature on the A record matches'},
        ],
    },
    'performance': {'traditional_dns': 18, 'doh': 32, 'dot': 27, 'max_time': 40},
}


# ---- Firewall

def firewall_log_view(logs):
    """What the log page shows, worked out from the packets tested so far."""
    now, rows = datetime.now(), []
    for e in reversed(logs):
        denied = e['action'] == 'DENY'
        risky = denied and e['dst_port'] in (23, 135, 445, 3389)
        rows.append({**e, 'source_ip': e['src_ip'], 'source_port': e.get('src_port', 'any'), 'dest_ip': e['dst_ip'], 'dest_port': e['dst_port'],
                     'action_color': ACTION.get(e['action'], 'secondary'), 'details': 'Blocked' if denied else 'Logged' if e['action'] == 'LOG' else 'Passed',
                     'threat_level': 'Often attacked port' if risky else '', 'threat_color': 'danger'})
    count = Counter(e['action'] for e in logs)
    since = lambda hours: sum(datetime.strptime(e['timestamp'], '%Y-%m-%d %H:%M:%S') > now - timedelta(hours=hours) for e in logs)
    blocked = [e for e in logs if e['action'] == 'DENY']
    return {
        'logs': rows,
        'log_stats': {'allow_count': count['ALLOW'], 'deny_count': count['DENY'], 'log_count': count['LOG'], 'last_hour': since(1), 'last_24h': since(24)},
        'top_threats': {
            'sources': [{'ip': k, 'count': n} for k, n in Counter(e['src_ip'] for e in blocked).most_common(5)],
            'ports': [{'number': k, 'count': n} for k, n in Counter(e['dst_port'] for e in blocked).most_common(5)],
            'attacks': [{'type': k, 'count': n} for k, n in Counter(e['rule_name'] for e in blocked).most_common(5)],
        },
    }


def _rule(name, action, src, dst, port, protocol='TCP'):
    return {'name': name, 'action': action, 'source_ip': src, 'dest_ip': dst, 'port_range': port, 'protocol': protocol}


FIREWALL_SCENARIOS = [
    {
        'id': 'web-server', 'name': 'Web Server Protection', 'category': 'Servers', 'difficulty': 'Beginner', 'difficulty_color': 'success', 'icon': 'server',
        'description': 'Configure firewall for a public web server',
        'network': {'subnet': '192.168.1.0/24', 'users': 'Anyone on the internet', 'services': ['HTTP', 'HTTPS', 'SSH'], 'threats': ['Port scans', 'SSH password guessing']},
        'objectives': ['Allow HTTP (port 80) from anywhere', 'Allow HTTPS (port 443) from anywhere', 'Allow SSH (port 22) from the management network only', 'Block all other inbound traffic'],
        'security': {'level': 'Medium', 'level_color': 'warning', 'complexity': 'Low', 'complexity_color': 'success'},
        'rules': [
            _rule('Web: HTTP', 'ALLOW', 'any', '192.168.1.100', '80'),
            _rule('Web: HTTPS', 'ALLOW', 'any', '192.168.1.100', '443'),
            _rule('Web: SSH from management', 'ALLOW', '10.0.1.0/24', '192.168.1.100', '22'),
            _rule('Web: block the rest', 'DENY', 'any', '192.168.1.100', 'any', 'ANY'),
        ],
    },
    {
        'id': 'dmz', 'name': 'DMZ Configuration', 'category': 'Network zones', 'difficulty': 'Advanced', 'difficulty_color': 'danger', 'icon': 'network-wired',
        'description': 'Isolate DMZ servers from internal network',
        'network': {'subnet': '192.168.100.0/24', 'users': 'Staff and the public', 'services': ['HTTP', 'HTTPS'], 'threats': ['A hacked server used to reach the inside']},
        'objectives': ['DMZ servers can access internet', 'Internal users can access DMZ services', 'DMZ servers cannot access internal network', 'Internet cannot directly access internal network'],
        'security': {'level': 'High', 'level_color': 'success', 'complexity': 'High', 'complexity_color': 'danger'},
        'rules': [
            _rule('DMZ: keep out of the inside', 'DENY', '192.168.100.0/24', '10.0.0.0/24', 'any', 'ANY'),
            _rule('DMZ: staff to HTTP', 'ALLOW', '10.0.0.0/24', '192.168.100.0/24', '80'),
            _rule('DMZ: staff to HTTPS', 'ALLOW', '10.0.0.0/24', '192.168.100.0/24', '443'),
            _rule('DMZ: out to HTTP', 'ALLOW', '192.168.100.0/24', 'any', '80'),
            _rule('DMZ: out to HTTPS', 'ALLOW', '192.168.100.0/24', 'any', '443'),
            _rule('Inside: block the internet', 'DENY', 'any', '10.0.0.0/24', 'any', 'ANY'),
        ],
    },
    {
        'id': 'vpn', 'name': 'VPN Access Control', 'category': 'Remote access', 'difficulty': 'Intermediate', 'difficulty_color': 'warning', 'icon': 'user-lock',
        'description': 'Control remote access through VPN',
        'network': {'subnet': '10.8.0.0/24', 'users': 'Remote staff', 'services': ['OpenVPN', 'HTTPS', 'SSH'], 'threats': ['Stolen logins', 'Lost laptops']},
        'objectives': ['Allow VPN connections on port 1194', 'VPN users can access internal servers', 'Limit VPN users to specific services only', 'Log anything else VPN users try'],
        'security': {'level': 'High', 'level_color': 'success', 'complexity': 'Medium', 'complexity_color': 'warning'},
        'rules': [
            _rule('VPN: connect', 'ALLOW', 'any', '192.168.1.5', '1194', 'UDP'),
            _rule('VPN: HTTPS inside', 'ALLOW', '10.8.0.0/24', '10.0.0.0/24', '443'),
            _rule('VPN: SSH inside', 'ALLOW', '10.8.0.0/24', '10.0.0.0/24', '22'),
            _rule('VPN: log the rest', 'LOG', '10.8.0.0/24', 'any', 'any', 'ANY'),
        ],
    },
]
for _s in FIREWALL_SCENARIOS:
    _s['rules_count'] = len(_s['rules'])
    _s['key_rules'] = [{'action': r['action'], 'action_color': ACTION[r['action']], 'description': r['name'].split(': ', 1)[1]} for r in _s['rules']]


# ---- Suspicious activity

def suspicious_view(events):
    """What the suspicious activity page shows, worked out from the simulated traffic."""
    recent = list(reversed(events[-50:]))
    kinds = Counter(e.get('attack_type') for e in events)
    rows = []
    for i, e in enumerate(recent, 1):
        name, colour, severity, text = ATTACKS.get(e.get('attack_type'), ('Unknown', 'secondary', 'Low', ''))
        rows.append({'id': i, 'timestamp': e['timestamp'].strftime('%H:%M:%S'), 'type': name, 'type_color': colour, 'source_ip': e['src_ip'],
                     'severity': severity, 'severity_color': SEVERITY[severity.lower()], 'description': f"{text} (to {e['dst_ip']}:{e['dst_port']})"})

    def seen(kind, name):
        n = kinds[kind]
        return {'name': name, 'status': f'{n} seen' if n else 'Clear', 'status_color': 'danger' if n else 'success', 'risk_level': min(100, n * 20), 'risk_color': 'danger' if n > 2 else 'warning' if n else 'success'}

    score = min(100, 25 * (kinds['malware_c2'] > 0) + 25 * (kinds['data_exfiltration'] > 0) + 15 * (kinds['ddos'] > 0) + 10 * (kinds['port_scan'] > 0) + min(25, len(events)))
    level, colour = ('High', 'danger') if score >= 65 else ('Medium', 'warning') if score >= 30 else ('Low', 'success')
    outside = sum(e['src_ip'].startswith('203.0.113.') for e in events)
    return {
        'anomalies': rows, 'total_events': len(events),
        'behavioral_indicators': [seen('port_scan', 'Port scanning'), seen('data_exfiltration', 'Large uploads'), seen('ddos', 'Request floods'), seen('malware_c2', 'Regular beaconing')],
        'threat_stats': {'port_scanning': kinds['port_scan'], 'ddos_attempts': kinds['ddos'], 'malware_cc': kinds['malware_c2'], 'data_exfil': kinds['data_exfiltration']},
        'geographic_threats': [{'country': 'Outside the network', 'count': outside}, {'country': 'Inside the network', 'count': len(events) - outside}],
        'risk_assessment': {'score': score, 'level': level, 'color': colour},
        'ml_models': [
            {'name': 'Port scan detector', 'accuracy': 96, 'status_color': 'success', 'description': 'Example figure: many ports from one address'},
            {'name': 'Beacon detector', 'accuracy': 88, 'status_color': 'warning', 'description': 'Example figure: evenly spaced connections'},
            {'name': 'Upload detector', 'accuracy': 91, 'status_color': 'success', 'description': 'Example figure: uploads far above normal'},
        ],
        'threat_timeline': [{'time': r['timestamp'], 'title': r['type'], 'description': r['description'], 'severity_color': r['severity_color'], 'source': e['src_ip'], 'target': e['dst_ip']}
                            for r, e in list(zip(rows, recent))[:8]],
    }


# ---- Forensics

def _node(label, icon, colour='primary', compromised=False):
    return {'type': 'node', 'label': label, 'icon': icon, 'color': colour, 'compromised': compromised}


TOOLS = [{'name': 'Packet viewer', 'icon': 'network-wired'}, {'name': 'Log search', 'icon': 'search'}, {'name': 'Timeline builder', 'icon': 'clock'}, {'name': 'File hash check', 'icon': 'fingerprint'}]

FORENSICS = {
    'data_breach': {
        'title': 'Data Breach Investigation', 'icon': 'database', 'category': 'Data theft', 'difficulty': 'Advanced', 'difficulty_color': 'danger', 'duration': '45 minutes',
        'description': 'Suspicious data exfiltration detected from internal host',
        'objectives': ['Find the computer the data left from', 'Work out how much was sent, and where', 'List the files that were opened', 'Decide what to shut off first'],
        'evidence': [('network-wired', 'primary', 'Packets', 'Two large uploads to an outside address'), ('file-alt', 'info', 'Logs', 'Web server and file server entries'), ('shield-alt', 'warning', 'Firewall', 'Record of the traffic that left')],
        'skills': ['Packet analysis', 'Log correlation', 'Timeline building'],
        'nodes': [_node('File server', 'server'), _node('192.168.1.150', 'desktop', 'danger', True), _node('Firewall', 'shield-alt', 'warning'), _node('198.51.100.50 (outside)', 'cloud', 'secondary')],
        'iocs': [('Address', '198.51.100.50', 'globe', 'danger'), ('File', 'customer_data.xlsx', 'file', 'warning'), ('Request', 'POST /api/download/database.sql', 'code', 'warning')],
        'vector': ('Misused staff login', 72, 'warning'), 'actor': ('Low to medium', 'Data theft', 'Not known; possibly an insider'),
    },
    'malware_infection': {
        'title': 'Malware C2 Communication', 'icon': 'bug', 'category': 'Malware', 'difficulty': 'Intermediate', 'difficulty_color': 'warning', 'duration': '30 minutes',
        'description': 'Host showing signs of malware communication',
        'objectives': ['Find the infected computer', 'Spot the pattern in its connections', 'Find how the malware survives a restart', 'Write a rule that would block it'],
        'evidence': [('network-wired', 'primary', 'Packets', 'Small, regular messages to one server'), ('cogs', 'warning', 'Registry', 'A new start-up entry'), ('globe', 'danger', 'DNS', 'Look-ups of a known bad name')],
        'skills': ['Beacon detection', 'Host analysis', 'Writing firewall rules'],
        'nodes': [_node('192.168.1.75', 'desktop', 'danger', True), _node('DNS server', 'server'), _node('Firewall', 'shield-alt', 'warning'), _node('203.0.113.35 (outside)', 'cloud', 'secondary')],
        'iocs': [('Address', '203.0.113.35', 'globe', 'danger'), ('Name', 'evil-c2.example', 'link', 'danger'), ('Registry', 'HKLM\\...\\CurrentVersion\\Run', 'cogs', 'warning')],
        'vector': ('Program opened by the user', 81, 'danger'), 'actor': ('Medium', 'Keeping control of the computer', 'Not known'),
    },
    'port_scan_attack': {
        'title': 'Network Reconnaissance', 'icon': 'search', 'category': 'Reconnaissance', 'difficulty': 'Beginner', 'difficulty_color': 'success', 'duration': '20 minutes',
        'description': 'External host performing network scanning',
        'objectives': ['Find where the scan came from', 'Work out what type of scan it was', 'List the open ports it found', 'Decide whether to block it'],
        'evidence': [('network-wired', 'primary', 'Packets', 'Many SYN packets and no finished connections'), ('shield-alt', 'warning', 'Firewall', 'Denied connections, one port after another')],
        'skills': ['Reading TCP flags', 'Spotting scans', 'Reading firewall logs'],
        'nodes': [_node('203.0.113.10 (outside)', 'cloud', 'danger'), _node('Firewall', 'shield-alt', 'warning'), _node('Web server', 'server')],
        'iocs': [('Address', '203.0.113.10', 'globe', 'danger'), ('Pattern', 'SYN to ports 20 to 99 in order', 'list', 'warning')],
        'vector': ('Scan from the internet', 95, 'success'), 'actor': ('Low', 'Looking for a way in', 'Not known; likely automatic'),
    },
}


def forensics_list():
    return [{**s, 'id': k, 'evidence': [{'icon': i, 'color': c, 'type': t, 'description': d} for i, c, t, d in s['evidence']]} for k, s in FORENSICS.items()]


def forensics_view(scenario_id, evidence):
    """Everything the case page needs, or None if there is no such case."""
    s = FORENSICS.get(scenario_id)
    if not s:
        return None
    packets, artifacts = evidence['packets'], evidence['artifacts']
    first = packets[0] if packets else {'src': '-', 'dst': '-'}
    items = [{'id': f'P{i}', 'timestamp': p['time'], 'type': 'Packet', 'type_color': 'primary', 'source': p['src'], 'description': p['info'], 'confidence': 95, 'confidence_color': 'success'} for i, p in enumerate(packets, 1)]
    items += [{'id': f'A{i}', 'timestamp': 'See log', 'type': a['type'], 'type_color': 'info', 'source': a['source'], 'description': a['content'], 'confidence': 80, 'confidence_color': 'info'} for i, a in enumerate(artifacts, 1)]
    return {
        'scenario': {**s, 'id': scenario_id, 'objectives': [{'description': o, 'completed': False} for o in s['objectives']]},
        'investigation': {'status': 'Open', 'progress': 0, 'evidence_count': len(items), 'total_evidence': len(items)},
        'timeline_events': [{'timestamp': t['time'], 'event_type': t['severity'].capitalize(), 'description': t['event'], 'severity_color': SEVERITY[t['severity']], 'source': first['src'], 'destination': first['dst']} for t in evidence['timeline']],
        'network_nodes': s['nodes'], 'evidence_items': items, 'available_tools': TOOLS, 'investigation_notes': '',
        'indicators_of_compromise': [{'type': t, 'value': v, 'icon': i, 'color': c} for t, v, i, c in s['iocs']],
        'attack_analysis': dict(zip(('vector_type', 'vector_confidence', 'vector_color'), s['vector'])),
        'threat_actor': dict(zip(('sophistication', 'motivation', 'attribution'), s['actor'])),
    }
