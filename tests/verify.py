#!/usr/bin/env python3
"""Run a package's isolated Compose lab and preserve assertion evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import uuid


def assert_findings(output, template_id, minimum, maximum):
    findings = [json.loads(line) for line in output.splitlines() if line.strip()]
    if any(not isinstance(row, dict) or row.get('template-id') != template_id for row in findings):
        raise ValueError('Unexpected finding or template ID')
    if not 0 <= minimum <= maximum or not minimum <= len(findings) <= maximum:
        raise ValueError(f'Expected {minimum}..{maximum} findings; observed {len(findings)}')
    return findings


def run(package):
    package = package.resolve()
    config = json.loads((package / 'tests/lab.json').read_text())
    template = (package / config['template_path']).resolve()
    compose = (package / config['compose_file']).resolve()
    for path in (template, compose):
        if not path.is_relative_to(package) or not path.is_file():
            raise ValueError(f'Expected file within package: {path}')
    tests = config['tests']
    if not tests or not config['target_services']:
        raise ValueError('Tests and target services are required')
    names = [test['name'] for test in tests]
    if len(set(names)) != len(names) or any(not re.fullmatch(r'[a-zA-Z0-9_-]+', name) for name in names):
        raise ValueError('Test names must be unique simple identifiers')
    run_id = uuid.uuid4().hex[:12]
    evidence = package / 'evidence' / run_id
    evidence.mkdir(parents=True, exist_ok=False)
    prefix = ['docker', 'compose', '-p', 'nuclei-lab-' + run_id, '-f', str(compose)]
    timeout = int(config.get('timeout_seconds', 180))
    summary = {'template_sha256': hashlib.sha256(template.read_bytes()).hexdigest(),
               'tests': [], 'commands': [], 'assertions_passed': False}
    cert_dir = package / 'lab/certs'
    cert_files = [cert_dir / 'oidc.crt', cert_dir / 'oidc.key']
    had_certs = all(path.is_file() for path in cert_files)

    def command(label, arguments):
        args = prefix + arguments
        record = {'label': label, 'argv': args}
        summary['commands'].append(record)
        try:
            result = subprocess.run(args, cwd=package, capture_output=True, text=True, timeout=timeout)
            stdout, stderr = result.stdout, result.stderr
            record['exit_code'] = result.returncode
        except subprocess.TimeoutExpired as error:
            stdout, stderr = error.stdout or b'', error.stderr or b''
            stdout = stdout.decode(errors='replace') if isinstance(stdout, bytes) else stdout
            stderr = stderr.decode(errors='replace') if isinstance(stderr, bytes) else stderr
            record['exit_code'] = None
            record['error'] = 'timeout'
        (evidence / (label + '.stdout.log')).write_text(stdout)
        (evidence / (label + '.stderr.log')).write_text(stderr)
        if record['exit_code'] != 0:
            raise RuntimeError(f'{label} failed: see {evidence}')
        return stdout

    started = False
    try:
        if not had_certs:
            generation = subprocess.run(
                ['sh', str(package / 'lab/generate_lab_cert.sh')],
                cwd=package, capture_output=True, text=True, timeout=30)
            (evidence / 'cert-generation.stdout.log').write_text(generation.stdout)
            (evidence / 'cert-generation.stderr.log').write_text(generation.stderr)
            summary['commands'].append({
                'label': 'cert-generation',
                'argv': ['sh', str(package / 'lab/generate_lab_cert.sh')],
                'exit_code': generation.returncode,
            })
            if generation.returncode != 0:
                raise RuntimeError('cert-generation failed')
        rendered = json.loads(command('compose-config', ['config', '--format', 'json']))
        services = rendered['services']
        scanner_config = services[config['scanner_service']]
        if '@sha256:' not in scanner_config.get('image', ''):
            raise ValueError('Pin the scanner image by digest')
        for name in config['target_services']:
            health = services[name].get('healthcheck', {})
            if not health.get('test') or health.get('disable') or health['test'] == ['NONE']:
                raise ValueError(f'Target {name} requires a readiness healthcheck')
        started = True
        command('startup', ['up', '-d', '--wait', '--wait-timeout', str(max(1, timeout - 10)),
                            *config['target_services']])
        scanner = ['run', '--rm', '--no-deps', '-T', config['scanner_service']]
        command('version', scanner + ['-version'])
        common = ['-t', config['container_template'], '-duc', '-nc']
        command('validate', scanner + common + ['-validate'])
        for test in tests:
            output = command('test-' + test['name'], scanner + common +
                             ['-u', test['target'], '-jsonl', '-silent'] + test.get('extra_args', []))
            findings = assert_findings(output, config['template_id'], test['min_matches'], test['max_matches'])
            (evidence / (test['name'] + '.jsonl')).write_text(output)
            command('debug-' + test['name'], scanner + common +
                    ['-u', test['target'], '-debug'] + test.get('extra_args', []))
            trace = (evidence / ('debug-' + test['name'] + '.stderr.log')).read_text()
            expected_trace = {
                'vulnerable': ('HTTP/1.1 401 Unauthorized', '"error":"invalid_client"'),
                'vulnerable_spaced': ('HTTP/1.1 400 Bad Request', '"error": "invalid_client"'),
                'patched': ('HTTP/1.1 400 Bad Request', '"error":"unsupported_grant_type"'),
                'oauth_disabled': ('"oauth_enabled":false',),
            }[test['name']]
            if any(marker not in trace for marker in expected_trace):
                raise ValueError(f'Missing expected product response in {test["name"]} trace')
            if test['name'] == 'oauth_disabled' and 'POST /js/oidc-oauth/token-endpoint/' in trace:
                raise ValueError('OAuth-disabled control unexpectedly sent a token request')
            summary['tests'].append({'name': test['name'], 'observed_matches': len(findings),
                                     'expected_min': test['min_matches'], 'expected_max': test['max_matches']})
        summary['assertions_passed'] = True
    except Exception as error:
        summary['error'] = str(error)
    finally:
        if started:
            try:
                log_output = command('application-logs', ['logs', '--no-color', *config['target_services']])
                forwarded = [
                    json.loads(line.split(' | ', 1)[1])
                    for line in log_output.splitlines()
                    if ' | {"event": "token_request"' in line
                ]
                summary['provider_forwarded_requests'] = len(forwarded)
                summary['invalid_credentials_confirmed'] = (
                    len(forwarded) == 4 and all(
                        event.get('client_id_is_invalid_probe')
                        and event.get('client_secret_is_invalid_probe')
                        and event.get('grant_type') == 'client_credentials'
                        for event in forwarded
                    )
                )
                if summary['invalid_credentials_confirmed']:
                    counts = {endpoint: sum(event.get('endpoint') == endpoint for event in forwarded)
                              for endpoint in ('/token', '/token-spaced')}
                    summary['provider_endpoint_counts'] = counts
                    summary['invalid_credentials_confirmed'] = counts == {'/token': 2, '/token-spaced': 2}
                if not summary['invalid_credentials_confirmed']:
                    summary['assertions_passed'] = False
                    summary['logs_error'] = 'Provider forwarding evidence did not match the four vulnerable checks'
            except Exception as error:
                summary['assertions_passed'] = False
                summary['logs_error'] = str(error)
            try:
                command('cleanup', ['down', '--remove-orphans'])
                summary['cleanup_passed'] = True
            except Exception as error:
                summary['cleanup_passed'] = False
                summary['cleanup_error'] = str(error)
        if not had_certs:
            for path in cert_files:
                path.unlink(missing_ok=True)
            summary['lab_certificate_removed'] = all(not path.exists() for path in cert_files)
        (evidence / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps({'evidence': str(evidence), **summary}, indent=2))
    return 0 if summary['assertions_passed'] and summary.get('cleanup_passed') else 1


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package', type=Path)
    raise SystemExit(run(parser.parse_args().package))
