# 세인트 세이야 성역 12궁편 PS2 한글패치

PS2 일본판 **聖闘士星矢 -聖域十二宮編- (SLPS-25476)**용 비공식 한국어 패치입니다. 스토리 대사·튜토리얼·메뉴·모드 설명·캐릭터 이름·장 제목과 그림 글자를 한국어로 바꾸고 오프닝 동영상에 한글 제목 자막을 넣었으며, **16:9 와이드 패치**를 함께 제공합니다. 현재 배포판은 **v1.1 (2026-12-10)**입니다.

[패치 다운로드](https://github.com/snake759494/saint-seiya-sanctuary-ps2-korean-patch/releases/latest) · [16:9 와이드 패치](#169-와이드-패치-pcsx2) · [기술 설명](docs/TECHNICAL.md) · [재빌드](docs/BUILD.md) · [변경 기록](CHANGELOG.md) · [권리 안내](RIGHTS.md)

릴리즈 첨부 파일은 한글패치 **Saint_Seiya_Sanctuary_KO_v1.1.xdelta**와 와이드 패치 **SLPS-25476_8CCB5C76.pnach** 두 개입니다. 원본 및 완성 ISO, 추출한 게임 파일, 글꼴 파일, 외부 실행 파일은 포함하지 않습니다.

![타이틀](docs/images/01_title.jpg)

## 게임 소개 및 대상 버전

「세인트 세이야 성역 12궁편」은 반다이가 2005년 일본에서 낸 3D 대전 격투 게임으로, 개발은 딤프스가 맡았습니다. 쿠루마다 마사미의 만화 「성투사 성시(세인트 세이야)」의 성역 12궁 편을 다룹니다. 세이야·시류·효가·슌·잇키 등 브론즈 세인트와 12명의 골드 세인트, 실버 세인트까지 30명 가까운 캐릭터가 나옵니다. 백양궁부터 쌍어궁을 지나 교황의 방까지 오르는 스토리 모드 「황금 12궁」, 대전 모드 「천일전쟁」, 교황이 되어 싸우는 「환롱마황권」, 도감·사운드를 모으는 컬렉션 모드가 있습니다.

## 적용할 원본

| 확인 대상 | 값 |
| --- | --- |
| 원본 크기 | 1,585,217,536 바이트 |
| 원본 MD5 | `3be9cdf5f83e34dc48fad5972683228a` |
| 원본 SHA-256 | `e9ee86434e97afb720db750ea3b54cdddc0827ffd721c931d1e92f12cd8fc529` |
| xdelta SHA-256 | `d0ae55a2c66a2bb41be346cbd5706382ef985e7a09d4ef530627ffd57348970e` |
| 와이드 패치 SHA-256 | `8a219ec73cb664f51c816ccad3ae924a919a1da5f566102ff733809e8e34282c` |
| 완성 ISO 크기 | 1,585,217,536 바이트 (원본과 같음) |
| 완성 ISO MD5 | `e88e440092c43a837b8df38395e2bcf1` |
| 완성 ISO SHA-256 | `5ad3a85d966672c73a48f5e8c9394a97fee48c24d7eabd56e41aa33aa1c62191` |

원본 게임 파일은 사용자가 별도로 준비해야 합니다. 다른 패치가 적용된 ISO 에 덧씌우지 말고 항상 위 원본에 적용하세요. CHD·CSO 는 ISO 로 바꾼 뒤 적용해야 합니다.

## 패치 적용 방법

1. 릴리즈에서 `Saint_Seiya_Sanctuary_KO_v1.1.xdelta`(약 13MB)를 받습니다.
2. xdeltaUI 의 **Apply Patch** 탭에서 **Patch** 에 xdelta 파일, **Source File** 에 원본 ISO, **Output File** 에 새 파일명(예: `Saint Seiya - Sanctuary Juunikyuu-hen (Korean).iso`)을 지정하고 **Patch** 를 누릅니다.
3. 결과 ISO 의 해시를 위 표와 비교합니다.

명령줄에서는 다음과 같이 적용합니다.

```powershell
.\xdelta3.exe -d -s '.\Saint Seiya - Sanctuary Juunikyuu-hen (Japan).iso' '.\Saint_Seiya_Sanctuary_KO_v1.1.xdelta' '.\Saint Seiya - Sanctuary Juunikyuu-hen (Korean).iso'
```

원본·패치·결과 해시를 자동 검사하는 도구도 있습니다(Python 3 필요).

```powershell
python tools/apply_release.py --xdelta '.\xdelta3.exe' --source '.\Saint Seiya - Sanctuary Juunikyuu-hen (Japan).iso' --patch '.\Saint_Seiya_Sanctuary_KO_v1.1.xdelta' --output '.\Saint Seiya - Sanctuary Juunikyuu-hen (Korean).iso'
```

원본판의 세이브 스테이트는 불러오지 마세요. 이어 하기는 게임 안 메모리 카드 저장으로 하세요.

## 16:9 와이드 패치 (PCSX2)

게임 옵션에는 와이드 화면 설정이 없습니다. [PCSX2 공식 패치 모음](https://github.com/PCSX2/pcsx2_patches)에 일본판용 16:9 패치(`SLPS-25476_7970F63C.pnach`)가 있지만, 한글패치는 글꼴 표를 고치느라 실행 파일이 바뀌어 게임 CRC 가 **8CCB5C76** 으로 달라지므로 그대로는 켜지지 않습니다. 한글판 실행 파일에서 패치 위치의 명령이 원본과 같은 것을 확인하고 CRC 에 맞춘 `SLPS-25476_8CCB5C76.pnach`를 만들어 함께 배포합니다. 쓰지 않아도 한글패치는 그대로 작동합니다.

1. `SLPS-25476_8CCB5C76.pnach`를 PCSX2의 `patches` 폴더에 넣습니다. 파일 이름을 바꾸지 마세요.
2. PCSX2 게임 목록에서 게임을 오른쪽 클릭 → **속성 → 패치**에서 **Widescreen 16:9**를 켭니다. (또는 설정의 **와이드스크린 패치 사용**)
3. 게임을 완전히 종료한 뒤 다시 실행합니다.

- 대전 화면과 3D 연출은 좌우로 더 넓게 보입니다. 메뉴·선택 화면 같은 2D 화면은 가로로 늘어납니다.
- 한글패치를 적용하지 않은 일본판에는 이 파일이 아니라 PCSX2에 들어 있는 원래 패치를 쓰세요.

| | |
| --- | --- |
| ![16:9 와이드 1](docs/images/12_wide_1.jpg) | ![16:9 와이드 2](docs/images/13_wide_2.jpg) |
| ![16:9 와이드 3](docs/images/14_wide_3.jpg) | |

## 작업 내용과 범위

| 구분 | 내용 |
| --- | --- |
| 대사 | 스토리 모드 대사·나레이션, 튜토리얼, 확인창 (약 13,000줄) |
| 메뉴·설명 | 메인·모드 메뉴와 설명, 옵션, 일시정지·대전 후 메뉴, 컬렉션 메뉴 |
| 캐릭터 | 이름표·선택 화면·VS 화면의 클로스 이름과 이름 |
| 그림 글자 | 12궁 명판, 장 제목 자막, 필살기 세로 글씨, 만화풍 효과음, 결과 등급, 엔딩 그림, 스토리 선택 로고 |
| 맞춤 | 원본 글자의 잉크 영역 위치·크기를 재서(`tools/fit.py`) 같은 자리에 나눔스퀘어네오·서울한강체로 다시 그림. 아주 작은 글자만 갈무리 |
| 타이틀·동영상 | 원본 로고는 가리지 않고 타이틀 화면·스토리 선택·오프닝 동영상 로고 아래에 작은 한글 제목 자막(「세인트 세이야 성역 12궁편」, 「세인트 세이야」). 저작권 표기 한글화 |
| 와이드 | PCSX2용 16:9 패치 |
| 번역하지 않은 것 | 원래 영문인 그림(READY, YOU WIN, ATTACK 등), 음성. 오프닝 동영상에는 원래 일본어 자막이 없음 |

번역 규칙은 [translation/conventions.md](translation/conventions.md)에 있습니다.

## 스크린샷

| | |
| --- | --- |
| ![모드 메뉴](docs/images/02_menu.jpg) | ![프롤로그](docs/images/03_prologue.jpg) |
| ![스토리 VS](docs/images/04_story_vs.jpg) | ![대사](docs/images/05_dialogue.jpg) |
| ![튜토리얼](docs/images/06_tutorial.jpg) | ![캐릭터 선택](docs/images/07_select.jpg) |
| ![스테이지 선택](docs/images/08_stage.jpg) | ![VS 화면](docs/images/09_vs.jpg) |
| ![대전](docs/images/10_battle.jpg) | ![대전 후 메뉴](docs/images/11_after_menu.jpg) |
| ![오프닝 동영상 자막](docs/images/15_opening.jpg) | ![스토리 선택 로고](docs/images/16_story_logo.jpg) |

## 검증 범위와 제한

- 원본 ISO → xdelta → 결과 ISO 의 바이트 단위 일치.
- 오프닝 동영상(GX_JP.SFD)의 로고 구간 GOP 만 다시 인코딩해 같은 크기로 다시 다중화하고, PCSX2 에서 재생 확인.
- 텍스트 13,105줄 모두 삽입 확인(누락 0).
- 원본 이미지 9,037장(중복 제외 2,029장)을 한글판과 비교해 전수 검사. 일본어가 남은 것은 일본판이 읽지 않는 유럽판 언어 파일뿐.
- PCSX2 에서 타이틀·모드 메뉴·스토리 1장(백양궁) 대사와 튜토리얼·대전 모드(캐릭터·스테이지 선택, VS, 대전, 대전 후 메뉴)를 확인. 치트로 컬렉션과 교황 모드를 열어 확인.
- 16:9 패치는 한글판(CRC 8CCB5C76)에서 켜지고 대전 화면이 넓어지는 것을 확인.

**처음부터 끝까지 이어서 플레이하지는 않았고(결과 등급 화면과 엔딩 연출은 미확인), 실기 PS2 검증도 하지 않았습니다.** 오류 제보에는 패치 버전, PCSX2 버전, 화면과 재현 순서를 적어 주세요. 게임 ISO 나 추출 파일은 첨부하지 마세요.

## 저장소 구성 및 권리

- `trans/ko/`: 한국어 번역, `translation/`: 번역 규칙
- `tools/`: 제작·검사 도구와 패치 적용(`apply_release.py`)
- `patches/`: PCSX2용 16:9 와이드 패치
- `docs/`, `validation/`, `LICENSES/`: 문서, 해시 기록, 글꼴 라이선스

이 프로젝트는 공식 한국어판이 아니며 권리자의 지원·승인을 뜻하지 않습니다. [글꼴 출처](docs/FONT_CREDITS.md)와 [권리 안내](RIGHTS.md)를 참고하세요.
