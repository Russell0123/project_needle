set -eu
ffmpeg -loglevel error -f lavfi -i "color=0x163044:s=960x540:r=10:d=8,drawtext=text='NEEDLE   /   STITCH SPACING':x=80:y=80:fontsize=38:fontcolor=white,drawbox=x=80:y=190:w=800:h=240:t=fill:c=white,drawtext=text='0.42 mm':x=260:y=240:fontsize=110:fontcolor=black:enable='between(t,3,5.9)'" -i voice.wav -af apad -t 8 -c:v libvpx -threads 2 -c:a libopus clip.webm
ffmpeg -loglevel error -i clip.webm -vn -ar 16000 -ac 1 decoded.wav
ffmpeg -loglevel error -ss 4 -i clip.webm -frames:v 1 frame.png
ffmpeg -loglevel error -i frame.png -vf crop=800:240:80:190 field.png
tesseract field.png stdout --psm 7 2>/dev/null >ocr.txt
