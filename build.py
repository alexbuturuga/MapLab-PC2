"""Build the external K700 reference first, then add the MapLab observer."""
from __future__ import print_function
import os
import shutil
import subprocess
import sys
import hashlib
sys.dont_write_bytecode = True
import check_build
from os.path import join, dirname, exists

game, work = sys.argv[1:]
cache = dirname(work)
client = join(dirname(cache), 'Client')
source = join(work, 'Native-Coop-54c3601f28d1272bc1442e6154dcc2b4986a1e1c')
probe = os.path.abspath('map_probe.py')

def copy_tree(src, dst, *options):
    if subprocess.call(['robocopy', src, dst, '/E', '/XJ', '/R:0', '/W:0',
                        '/NFL', '/NDL', '/NJH', '/NJS'] + list(options)) >= 8:
        raise RuntimeError('Copy failed: ' + src)

def compile_step(name):
    subprocess.check_call([sys.executable, '-E', '-s', name], cwd=source)
    if name == 'process_global_variables.py':
        # Preserve every index in the first persistent MapLab3D build. The
        # compiler discovers presentation variables before script variables.
        paths = [join(source, 'output', f) for f in ('variables.txt', 'variable_uses.txt')]
        groups = []
        for path in paths:
            with open(path, 'rb') as data:
                groups.append(data.read().splitlines())
        names, uses = groups
        if len(names) != len(uses):
            raise ValueError('Mismatched variable table')
        def added(i):
            if names[i].startswith("market_"):
                return 5
            if names[i].startswith("roster_"):
                return 4
            if names[i].startswith("army_"):
                return 3
            if names[i].startswith("travel_"):
                return 2
            return names[i].startswith('sheet_') or names[i] in ('ml_award', 'ml_leader', 'ml_partner')
        order = sorted(range(len(names)), key=added)
        previous = [names[i] for i in order if not added(i)]
        if hashlib.sha256(b'\n'.join(previous)).hexdigest() != '2b2eddb41baeb460c48ab715b7c8cd6135212cf71391fdc9bb7d135ef1854caf':
            raise ValueError('Incompatible MapLab3D variable layout')
        for path, values in zip(paths, groups):
            with open(path, 'w') as data:
                for i in order:
                    data.write(values[i] + '\n')

subprocess.check_call(['tar', '-xf', join(cache, 'src.zip'), '-C', work])
shutil.copyfile('encounter.py', join(source, 'encounter.py'))
shutil.copyfile('arena.py', join(source, 'arena.py'))
shutil.copyfile('bridge.py', join(source, 'bridge.py'))
shutil.copyfile('persistence.py', join(source, 'persistence.py'))
for name in ('hero.py', 'hero_ui.py', 'company.py', 'market.py'):
    shutil.copyfile(name, join(source, name))
with open(join(source, 'module_presentations.py'), 'a') as output:
    output.write('\nimport hero_ui\nhero_ui.install(presentations)\nimport company\ncompany.install(presentations)\n')
with open(join(source, 'module_simple_triggers.py'), 'a') as output:
    output.write('\nimport persistence\nsimple_triggers.append(persistence.periodic())\n')
with open(join(source, 'module_mission_templates.py'), 'a') as output:
    output.write('\nimport arena\narena.install(mission_templates)\n')
for module, hook in [('scripts', 'extend_scripts(scripts)'),
                     ('game_menus', 'extend_menu(game_menus)')]:
    with open(join(source, 'module_' + module + '.py'), 'a') as output:
        output.write('\nimport encounter\nencounter.' + hook + '\n')
with open(join(source, 'build_module.bat')) as instructions:
    steps = [line.split()[1] for line in instructions if line.startswith('python ')]
if len(steps) != 29:
    raise RuntimeError('Unexpected reference build')
for step in steps:
    compile_step(step)
shutil.copyfile(probe, join(source, 'map_probe.py'))
with open(join(source, 'module_simple_triggers.py'), 'a') as triggers:
    triggers.write('\nexecfile("map_probe.py")\n')
compile_step('process_simple_triggers.py')
check_build.verify(join(source, 'output'))

native = join(client, 'Modules', 'Native')
if not exists(join(client, 'mb_warband_wse2_x64.exe')):
    copy_tree(game, client, '/XD', join(game, 'Modules'))
    copy_tree(join(game, 'Modules', 'Native'), native)
    subprocess.check_call(['tar', '-xf', join(cache, 'wse.zip'), '-C', client])
stage = join(work, 'MapLab')
copy_tree(native, stage)
copy_tree(join(source, 'output'), stage)
# Match the Windows checkout used by the campaign server.
for name in ('game_variables.txt', 'map.txt', 'module_config_template.ini', 'module.ini'):
    path = join(stage, name)
    with open(path, 'rb') as data:
        content = data.read().replace(b'\r\n', b'\n')
    with open(path, 'wb') as data:
        data.write(content.replace(b'\n', b'\r\n'))
target = join(client, 'Modules', 'MapLab3D')
backup = join(work, 'previous')
if exists(target):
    os.rename(target, backup)
try:
    os.rename(stage, target)
except OSError:
    if exists(backup):
        os.rename(backup, target)
    raise
print('MapLab3D: ' + target)
