# 기술 설명

- **아카이브:** 게임 데이터는 AFS 아카이브 하나에 들어 있고, 항목 다수가 CMPS(LZ) 압축이다(`tools/afs.py`, `tools/lz.py`). 항목은 원래 섹터 수를 지켜야 부팅되므로, 커진 항목은 최적 파싱 압축(`tools/lzopt.py`)으로 원래 칸 안에 맞춘다(`tools/isobuild.py`).
- **텍스트:** 메시지 파일의 UTF-16 문자열을 뽑아(`tools/extract.py`, `tools/textio.py`) 번역을 다시 넣는다. 루비(`[聖闘士|セイント]`)와 색·버튼 제어 코드를 그대로 지킨다(`tools/check.py`).
- **글꼴:** 게임 글꼴(`font.bin`)의 폭 20 이상 한자 슬롯에 한글 883자를 그려 넣고, 실행 파일의 문자 → 슬롯 표를 고친다(`tools/font.py`). 그래서 실행 파일이 바뀌어 PCSX2 게임 CRC 가 7970F63C → 8CCB5C76 이 된다.
- **이미지:** FJF 컨테이너 안 TIM2 텍스처를 풀고 다시 인코딩한다(`tools/fjf.py`, `tools/tim.py`, `tools/imgedit.py`). 원본 글자의 알파·밝기 마스크에서 잉크 영역을 재고(양끝 별자리 기호는 제외), 불투명 그림은 원래 글자를 지운 뒤(inpaint) 같은 높이·자리에 한글을 그리고 원본 글자색 표본으로 채운다(`tools/fit.py`, `tools/images.py`).
- **전수 검사:** 원본과 한글판 ISO 에서 모든 그림을 뽑아 해시로 비교하고, 바뀌지 않은 그림을 접촉 시트로 확인했다(`tools/sheet.py`, `tools/montage.py`).
- **와이드:** 공식 패치의 `0015e300` 명령(lui v1,0x3f80 → 0x3f40)이 한글판 실행 파일에서도 같은 자리에 같은 값인 것을 확인하고 CRC 만 바꿔 옮겼다(`patches/`).
