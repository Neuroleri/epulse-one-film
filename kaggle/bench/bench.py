# Times the film's own frames at full 1080p on Kaggle: Cycles on the GPU, then Eevee.
import subprocess, time, os
def sh(c, **k):
    t = time.time(); p = subprocess.run(c, shell=True, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **k)
    print('$', c[:150], '| exit', p.returncode, '| %.1f s' % (time.time() - t)); print(p.stdout[-3500:], flush=True); return p
sh('nvidia-smi -L; nproc')
sh('apt-get update -qq; apt-get install -y -qq libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libegl1 libsm6 libxkbcommon0 >/dev/null')
sh('mkdir -p /tmp/b && curl -fsSL https://download.blender.org/release/Blender4.2/blender-4.2.3-linux-x64.tar.xz | tar -xJ -C /tmp/b --strip-components=1')
sh('git clone -q --depth 1 https://github.com/Neuroleri/epulse-one-film.git /tmp/film')
G = " 2>&1 | grep -E 'RENDERED|GPU dev|refus|rror|Traceback|line ' "
W = '/kaggle/working'
sh('cd /tmp/film && CUDA_VISIBLE_DEVICES=0 /tmp/b/blender -b -noaudio -P scene.py -- --gpu --frames 60,61,200,264,380 --samples 32 --out %s/cycles' % W + G)
sh('cd /tmp/film && /tmp/b/blender -b -noaudio -P scene.py -- --engine eevee --frames 60,61,200,264,380 --samples 32 --out %s/eevee' % W + G)
sh('ls -la %s/cycles %s/eevee' % (W, W))
