set -eu
cd "$(dirname "$0")"
ffmpeg -loglevel error -y -f lavfi -i "aevalsrc=if(between(t\,1.3\,1.39)\,0.5*sin(2*PI*800*t)\,0):s=48000:d=4" cue.wav
for i in 1 2; do
ffmpeg -loglevel error -y -f lavfi -i "color=0x193746:s=640x360:r=20:d=4,drawtext=text='Needle 0$i':x=30:y=40:fontsize=38:fontcolor=white,drawtext=text='0.4 mm':x=50:y=250:fontsize=32:fontcolor=white:enable='lt(t,2.5)',drawtext=text='0.8 mm':x=50:y=250:fontsize=32:fontcolor=white:enable='gte(t,2.5)',drawbox=x=210:y=110:w=220:h=100:c=orange:t=fill:enable='between(t,1.3,1.55)',drawtext=text=SAVE:x=260:y=135:fontsize=38:enable='between(t,1.3,1.55)'" -i cue.wav -c:v libvpx -threads 2 -c:a libopus 測試$i.webm
done
ffmpeg -loglevel error -y -i 測試1.webm -an -c copy 測試無聲.webm
for t in 0 1.4 2.6; do ffmpeg -loglevel error -y -ss "$t" -i 測試1.webm -frames:v 1 "$t.png"; done
