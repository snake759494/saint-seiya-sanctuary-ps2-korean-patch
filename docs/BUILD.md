# 재빌드

준비물: Python 3(numpy, Pillow, opencv-python), 원본 ISO, 서울한강체·나눔스퀘어네오·갈무리 글꼴, xdelta3. 저장소 최상위에 원본 ISO 와 글꼴을 두고 `trans/` 에 원문 표(`ja.tsv`, `ja2.tsv`)를 만든다.

```powershell
$env:PYTHONUTF8=1
python tools/extract.py      # 원문 표 trans/ja.tsv, ja2.tsv 생성
python tools/dumpall.py      # AFS 항목을 work/raw 에 풀기
cd tools; python movlogo.py GX_JP; cd ..  # 오프닝 로고 자막(work/t/GX_JP.SFD → work/mv/ko)
python tools/build.py        # (Korean).iso 생성
xdelta3 -e -0 -S none -f -s 'Saint Seiya - Sanctuary Juunikyuu-hen (Japan).iso' 'Saint Seiya - Sanctuary Juunikyuu-hen (Korean).iso' Saint_Seiya_Sanctuary_KO_v1.1.xdelta
```

원문 대조 자료는 일본어 원문이 들어 있어 저장소에 넣지 않았다. 이 저장소만으로는 바로 빌드되지 않을 수 있으며, 제작 방법을 살펴보기 위한 자료다.
