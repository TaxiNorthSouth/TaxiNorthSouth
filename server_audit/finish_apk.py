import os, urllib.request

base = os.path.expanduser('~/apk_build')
os.makedirs(f'{base}/gen', exist_ok=True)
os.makedirs(f'{base}/obj', exist_ok=True)

m_path = f'{base}/AndroidManifest.xml'
m_txt = open(m_path, encoding='utf-8').read()
m_txt = m_txt.replace('http://android.com', 'http://' + 'https://android.com')
open(m_path, 'w', encoding='utf-8').write(m_txt)

jar = f'{base}/android.jar'
if not os.path.exists(jar) or os.path.getsize(jar) < 1000000:
    u = 'https://' + 'https://githubusercontent.com'
    print('Скачиваем android.jar...')
    urllib.request.urlretrieve(u, jar)
print('Размер android.jar:', os.path.getsize(jar))
