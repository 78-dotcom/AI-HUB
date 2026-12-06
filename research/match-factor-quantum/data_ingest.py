"""Auditable Match-Factor data ingestion (stdlib only).

Live adapters:
- football-data.org v4 (X-Auth-Token required; explicit permission gate)
- NHL automated ingestion remains disabled pending written permission.

All eight Match-Factor directions are accepted by the normalized CSV importer:
NHL, NBA, KHL, FOOTBALL, TENNIS, AMERICAN_FOOTBALL (NFL/NCAA),
VOLLEYBALL and MLB. Acceptance by the importer does not mean a source,
license, sport-specific model or 20-match team history is available.
Every observation keeps source, retrieval timestamp and raw payload.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, os, sqlite3, urllib.error, urllib.parse, urllib.request
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

try:
    from source_audit import check_source_rights, load_rights_registry
except ImportError:  # package-style import
    from .source_audit import check_source_rights, load_rights_registry

SPORTS = {'NBA', 'NHL', 'KHL', 'FOOTBALL', 'TENNIS', 'AMERICAN_FOOTBALL', 'VOLLEYBALL', 'MLB'}
SCHEMA = '''
CREATE TABLE IF NOT EXISTS events (event_id TEXT PRIMARY KEY, sport TEXT NOT NULL, start_time_utc TEXT, home_name TEXT, away_name TEXT, status TEXT, home_score INTEGER, away_score INTEGER, competition TEXT, season TEXT, source TEXT NOT NULL, source_event_id TEXT, captured_at_utc TEXT NOT NULL, raw_sha256 TEXT NOT NULL, raw_json TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS idx_events_sport_start ON events(sport, start_time_utc);
CREATE TABLE IF NOT EXISTS snapshots (snapshot_id INTEGER PRIMARY KEY AUTOINCREMENT, source TEXT NOT NULL, requested_at_utc TEXT NOT NULL, request_url TEXT NOT NULL, http_status INTEGER NOT NULL, item_count INTEGER NOT NULL, payload_sha256 TEXT NOT NULL, payload_json TEXT NOT NULL);
'''

def utc_now(): return datetime.now(timezone.utc).isoformat()
def parse_utc(value):
    if not value: return None
    dt = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if dt.tzinfo is None: raise ValueError('Timestamps must include a timezone')
    return dt.astimezone(timezone.utc).isoformat()
def stable_id(sport, source, source_id): return f'{sport}:{source}:{source_id}'
def canonical_json(value): return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
def sha256_text(value): return hashlib.sha256(value.encode('utf-8')).hexdigest()

def request_json(url, headers=None):
    req = urllib.request.Request(url, headers={'User-Agent':'Match-Factor-Research/0.1', **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=25) as response:
            return json.loads(response.read().decode('utf-8')), response.status
    except urllib.error.HTTPError as exc:
        detail = exc.read(500).decode('utf-8', errors='replace')
        raise RuntimeError(f'HTTP {exc.code} from {url}: {detail}') from exc
    except urllib.error.URLError as exc: raise RuntimeError(f'Network error for {url}: {exc}') from exc

def normalize_nhl_game(game, captured):
    home, away = game.get('homeTeam') or {}, game.get('awayTeam') or {}
    gid = game.get('id')
    if gid is None: raise ValueError('NHL schedule item has no game id')
    def team_name(team):
        name = team.get('name')
        return name.get('default') if isinstance(name, dict) else name
    return {'event_id':stable_id('NHL','nhle',gid), 'sport':'NHL',
      'start_time_utc':parse_utc(game.get('startTimeUTC') or game.get('gameDate')),
      'home_name':team_name(home), 'away_name':team_name(away),
      'status':game.get('gameState') or game.get('gameScheduleState') or 'UNKNOWN',
      'home_score':home.get('score'), 'away_score':away.get('score'),
      'competition':game.get('gameType'), 'season':str(game.get('season') or ''),
      'source':'NHL Web API', 'source_event_id':str(gid), 'captured_at_utc':captured, 'raw':game}

def normalize_football_match(match, captured):
    mid = match.get('id')
    if mid is None: raise ValueError('football-data match has no id')
    score = (match.get('score') or {}).get('fullTime') or {}
    return {'event_id':stable_id('FOOTBALL','football-data.org',mid), 'sport':'FOOTBALL',
      'start_time_utc':parse_utc(match.get('utcDate')),
      'home_name':(match.get('homeTeam') or {}).get('name'),
      'away_name':(match.get('awayTeam') or {}).get('name'), 'status':match.get('status','UNKNOWN'),
      'home_score':score.get('home'), 'away_score':score.get('away'),
      'competition':(match.get('competition') or {}).get('name'),
      'season':str((match.get('season') or {}).get('startDate') or ''),
      'source':'football-data.org v4', 'source_event_id':str(mid), 'captured_at_utc':captured, 'raw':match}

def save_batch(db_path, source, request_url, payload, normalized, http_status=200, *, rights_registry=None):
    source_names = sorted({str(item.get('source') or source).strip() for item in normalized}) or [source]
    for source_name in source_names:
        eligible, reason, _ = check_source_rights(source_name, 'primary', rights_registry)
        if not eligible:
            raise PermissionError(f'Persistence blocked for source {source_name}: {reason}')
    captured, payload_text = utc_now(), canonical_json(payload)
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as con:
        con.executescript(SCHEMA)
        con.execute('INSERT INTO snapshots(source,requested_at_utc,request_url,http_status,item_count,payload_sha256,payload_json) VALUES(?,?,?,?,?,?,?)',
          (source,captured,request_url,http_status,len(normalized),sha256_text(payload_text),payload_text))
        for item in normalized:
            raw_text = canonical_json(item['raw'])
            con.execute('''INSERT INTO events(event_id,sport,start_time_utc,home_name,away_name,status,home_score,away_score,competition,season,source,source_event_id,captured_at_utc,raw_sha256,raw_json) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
              ON CONFLICT(event_id) DO UPDATE SET start_time_utc=excluded.start_time_utc,home_name=excluded.home_name,away_name=excluded.away_name,status=excluded.status,home_score=excluded.home_score,away_score=excluded.away_score,competition=excluded.competition,season=excluded.season,captured_at_utc=excluded.captured_at_utc,raw_sha256=excluded.raw_sha256,raw_json=excluded.raw_json''',
              (item['event_id'],item['sport'],item['start_time_utc'],item['home_name'],item['away_name'],item['status'],item['home_score'],item['away_score'],item['competition'],item['season'],item['source'],item['source_event_id'],item['captured_at_utc'],sha256_text(raw_text),raw_text))
    return len(normalized)

def sync_nhl(day, db_path):
    # NHL Terms of Service prohibit unauthorized automated scraping/harvesting.
    # Do not call or persist NHL web data until written permission/licensing is
    # recorded for the exact feed and intended use.
    raise PermissionError(
        'NHL automated ingestion is disabled pending written data permission. '
        'Use a properly licensed normalized CSV import instead.'
    )

def sync_football(day, db_path, token, competitions='PL,PD,BL1,SA,FL1,DED,CL', *, rights_registry=None):
    eligible, reason, _ = check_source_rights('football-data.org v4', 'primary', rights_registry)
    if not eligible:
        raise PermissionError(
            'football-data.org ingestion is blocked by the structured source-rights gate: '
            + reason
        )
    date.fromisoformat(day)
    params=urllib.parse.urlencode({'dateFrom':day,'dateTo':day,'competitions':competitions})
    url=f'https://api.football-data.org/v4/matches?{params}'
    payload,status=request_json(url,{'X-Auth-Token':token}); captured=utc_now()
    rows=[normalize_football_match(m,captured) for m in payload.get('matches',[])]
    return save_batch(db_path,'football-data.org v4',url,payload,rows,status,rights_registry=rights_registry)

def validate_import_rights(row, rights_registry=None):
    required = ('license_name', 'license_url', 'rights_for_betting',
                'rights_for_storage', 'rights_for_public_commercial_use')
    missing = [key for key in required if not (row.get(key) or '').strip()]
    if missing:
        raise ValueError(f'CSV missing mandatory rights declarations: {missing}')
    if not row['license_url'].strip().startswith(('https://', 'http://')):
        raise ValueError('license_url must be an http(s) URL to the applicable terms')
    source_label = (row.get('source') or '').strip().lower()
    terms_url = row['license_url'].strip().lower()
    if 'nba.com' in source_label or 'nba.com' in terms_url:
        raise PermissionError(
            'NBA.com statistics are prohibited for gambling-related use by '
            'NBA.com Terms of Use Section 9; use a separately licensed provider.'
        )
    denied = [key for key in required[2:] if row[key].strip().lower() not in ('yes', 'true', '1')]
    if denied:
        raise PermissionError(f'Data source is not cleared for this project: {denied}')
    if not source_label:
        raise ValueError('CSV source is required to match an exact rights-review record')
    source_name = row['source'].strip()
    eligible, reason, _ = check_source_rights(source_name, 'primary', rights_registry)
    if not eligible:
        raise PermissionError(f'Source {source_name} is not rights-cleared: {reason}')
    return True

def import_normalized_csv(csv_path, sport, db_path, *, rights_registry=None):
    sport=sport.upper()
    if sport not in SPORTS: raise ValueError(f'sport must be one of {sorted(SPORTS)}')
    captured=utc_now(); raw_rows=[]; normalized=[]
    with Path(csv_path).open(newline='',encoding='utf-8-sig') as f:
        reader=csv.DictReader(f); required={'source','source_event_id','start_time_utc','home_name','away_name',
          'license_name','license_url','rights_for_betting','rights_for_storage','rights_for_public_commercial_use'}
        missing=required-set(reader.fieldnames or [])
        if missing: raise ValueError(f'CSV missing columns: {sorted(missing)}')
        for row in reader:
            validate_import_rights(row, rights_registry)
            source=(row.get('source') or 'user_csv').strip(); sid=row['source_event_id'].strip(); raw_rows.append(dict(row))
            normalized.append({'event_id':stable_id(sport,source,sid),'sport':sport,
              'start_time_utc':parse_utc(row['start_time_utc']),'home_name':row['home_name'].strip(),'away_name':row['away_name'].strip(),
              'status':(row.get('status') or 'SCHEDULED').strip(),
              'home_score':int(row['home_score']) if row.get('home_score','').strip() else None,
              'away_score':int(row['away_score']) if row.get('away_score','').strip() else None,
              'competition':(row.get('competition') or '').strip(),'season':(row.get('season') or '').strip(),
              'source':source,'source_event_id':sid,'captured_at_utc':captured,'raw':dict(row)})
    return save_batch(db_path,f'{sport} CSV import',str(csv_path),raw_rows,normalized,rights_registry=rights_registry)

def main():
    p=argparse.ArgumentParser(description='Match-Factor auditable sports data ingestion'); p.add_argument('--db',default='data/match_factor.sqlite')
    sub=p.add_subparsers(dest='command',required=True)
    n=sub.add_parser('nhl'); n.add_argument('--date',required=True)
    f=sub.add_parser('football'); f.add_argument('--date',required=True); f.add_argument('--competitions',default='PL,PD,BL1,SA,FL1,DED,CL'); f.add_argument('--rights-registry',required=True)
    i=sub.add_parser('import-csv'); i.add_argument('--sport',required=True,choices=sorted(SPORTS)); i.add_argument('--file',required=True); i.add_argument('--rights-registry',required=True)
    a=p.parse_args()
    if a.command=='nhl':
        try: count=sync_nhl(a.date,a.db)
        except PermissionError as exc: p.error(str(exc))
    elif a.command=='football':
        token=os.environ.get('FOOTBALL_DATA_TOKEN')
        if not token: p.error('Set FOOTBALL_DATA_TOKEN in environment; never put API tokens in source code.')
        try: count=sync_football(a.date,a.db,token,a.competitions,rights_registry=load_rights_registry(a.rights_registry))
        except PermissionError as exc: p.error(str(exc))
    else: count=import_normalized_csv(a.file,a.sport,a.db,rights_registry=load_rights_registry(a.rights_registry))
    print(f'Stored {count} events in {a.db}')
if __name__=='__main__': main()