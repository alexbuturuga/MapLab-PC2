"""Build the external K700 reference first, then add the MapLab observer."""
from __future__ import print_function
import os
import shutil
import subprocess
import sys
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

subprocess.check_call(['tar', '-xf', join(cache, 'src.zip'), '-C', work])
shutil.copyfile('encounter.py', join(source, 'encounter.py'))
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
target = join(client, 'Modules', 'MapLabSim')
backup = join(work, 'previous')
if exists(target):
    os.rename(target, backup)
try:
    os.rename(stage, target)
except OSError:
    if exists(backup):
        os.rename(backup, target)
    raise
print('MapLabSim: ' + target)
