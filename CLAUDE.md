# 뭉치 작업 노트 (다음 대화에게)

뭉치는 바탕화면에서 사는 작은 픽셀 친구들이에요(Windows 펫 + Claude Code 모드).
이 노트는 다음 작업자(Claude)가 바로 이어서 일할 수 있게 남긴 인계 메모예요.

## 꼭 지킬 것

- **사용자에게는 한국어로** 답해요.
- 이름은 **뭉치**예요. "곰돌이 펫"이라고 부르지 않아요. 곰돌이는 기본 곰 스킨 이름일 뿐이에요.
- **이스터에그는 힌트 금지.** README, 도움말, 메뉴, 배포 메모, 모임 도감 어디에도 적지 않아요. 사용자가 "우연히 발견했으면 좋겠다"고 했어요. 숨은 내용은 이 공개 저장소가 아니라 **비공개 저장소 `zulu003/munchi-secret`**의 `개발-비밀노트.md`에만 적어요. 작업 전에 `~/.claude/munchi-secret`에 받아 두고 먼저 읽어요. 이스터에그를 바꾸면 그 노트도 고쳐서 그쪽에 푸시해요.
- **그림은 시안부터 보여 줘요.** 바로 넣지 말고 PIL로 크게 그린 비교 그림을 먼저 보내고, 사용자가 고르면 넣어요.
- **사용자가 고른 스킨을 바꾸지 않아요.** 시험은 `probe-*.json` 같은 따로 만든 설정 파일로만 해요.
- 펫 크기는 사용자가 원할 때만 바꿔요(기본은 "보통").
- 바탕화면이 찍힌 스크린샷은 사용자 배경화면이 나오니까 **사용자에게 보내지 않아요.** 직접 그린 그림이나 움짤은 보내도 돼요.
- 시험할 때 미디어 키, 화면 캡처, 종료를 실제로 누르지 않아요. 심부름 시험은 `open_url`을 막아 두고 해요.
- 시험 설치는 `--test-root` / `-Root`와 `-NoTask`를 붙여 임시 폴더에만 해요. `uninstall.ps1` 시험에는 반드시 `-NoTask`를 붙여요.
- 내가 띄운 프로그램만 꺼요.
- 저작권: 실존 캐릭터나 로고는 넣지 않아요. 그 캐릭터를 떠올리게 하는 옷 정도만 넣어요.
- 커밋에 사용자 개인 메일을 넣지 않아요. git 사용자 정보는 이 저장소에만 설정돼 있어요(zulu003, noreply 주소). 직접 쓴 커밋 끝에는 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`을 붙여요. `release.py`가 만드는 커밋에는 붙이지 않아요. main에 배포·푸시하는 건 허락받았어요.

## 어디에 뭐가 있나

| 무엇 | 위치 |
| --- | --- |
| 실제로 돌아가는 펫 | `~/.claude/pixel-pet/desktop_pet.pyw`, 스킨 `~/.claude/pixel-pet/skins/` |
| Claude Code 모드 | `~/.claude/mods/pixel-pet/` (`hooks/register.tsx`, 그림 `hooks/skins.ts`) |
| 공개 저장소 | `zulu003/munchi`, 이 폴더 (`~/.claude/munchi-repo`) |
| 펫을 켜는 예약 작업 | 작업 스케줄러의 "뭉치" |
| 파이썬 (PIL, numpy 있음) | `C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe` |

**작업 순서:** 항상 **실제 펫 파일**(`~/.claude/pixel-pet`)을 고쳐요. 그다음 `release.py`가 그 파일을 저장소로 복사해요. 저장소의 `desktop/desktop_pet.pyw`를 직접 고치면 다음 배포 때 덮어써져요.

## 새 컴퓨터에서 처음 시작할 때

2027년 1월 말에 예전 노트북을 처분해요. 새 컴퓨터에서는 이 순서로 준비해요.

1. 파이썬을 설치하고 `pip install pillow numpy`를 실행해요. 깃허브 CLI(`gh`)도 설치하고 `gh auth login`으로 zulu003 계정에 로그인해요.
2. 저장소 두 개를 받아요.
   - `gh repo clone zulu003/munchi ~/.claude/munchi-repo`
   - `gh repo clone zulu003/munchi-secret ~/.claude/munchi-secret` (비공개)
3. 두 저장소 모두에 커밋 정보를 저장소 안에만 설정해요. `git config user.name zulu003`, `git config user.email 351738202+zulu003@users.noreply.github.com`
4. 뭉치를 설치해서 실제 펫 파일을 만들어요. 릴리스의 `Munchi-Setup.exe`를 실행하거나 `setup/install.ps1`을 실행하면 돼요. 그러면 `~/.claude/pixel-pet`, `~/.claude/mods/pixel-pet`, 예약 작업 "뭉치"가 생겨요. `release.py`는 이 실제 파일을 복사해서 배포하니까 이 단계가 꼭 필요해요.
5. 아래 표의 파이썬 경로는 옛 노트북 기준이에요. 새 컴퓨터의 경로로 읽어요.

예전 노트북의 Claude 기억 노트는 따라오지 않아요. 필요한 건 모두 이 파일과 비공개 저장소에 적어 두었어요.

## 배포

저장소 폴더에서 이렇게 실행해요.

```
python setup/release.py "배포 메모"
```

이 한 줄이 버전 올리기, 펫·스킨·모드 복사, 커밋, 푸시, 설치 프로그램(`setup/dist/Munchi-Setup.exe`) 빌드, GitHub 릴리스 만들기를 다 해요.

배포한 뒤에는 이렇게 해요.

- 펫 다시 켜기: `powershell -NoProfile -ExecutionPolicy Bypass -File dev/restart_pet.ps1`
- 사용자 펫은 6시간마다 업데이트를 확인해요. 깃허브 raw 캐시 때문에 최대 5분쯤 늦을 수 있어요.

## 도구 (`dev/`)

| 파일 | 하는 일 |
| --- | --- |
| `food_art.py` | 도넛·식빵·버거 그림을 코드로 그려요(맛별, 표정별, 통통 점프, 흰 테두리). `python food_art.py <출력 폴더>` |
| `make_mod_skins.py` | 스킨 폴더를 모드 그림 파일로 바꿔요. `python make_mod_skins.py <skins 폴더> <skins.ts>` |
| `readme_art.py` | README 그림을 다시 만들어요(배너, 행진 움짤, 친구 12마리, 버튼, 아이콘). `python readme_art.py banner parade skins` 처럼 골라서 만들 수 있고, `out/`에 저장돼요. 만든 그림은 `docs/`, `docs/readme/`로 복사해요. |
| `probes/*.py` | 실제 펫 코드를 불러와 시험해요. 각자 `probe-*.json` 설정 파일을 써요. 지금까지 모두 통과했어요(말 알아듣기 89/89, 맛 21/21, 옷장 6/6, 심부름, 벽 말풍선 4/4). |

## 지금 상태 (v1.0.46, 2026-12-14)

- **친구 12마리:** 곰돌이, 고양이, 토끼, 펭귄, 오리, 닭, 개구리, 돼지, 데빌, 도넛, 버거, 식빵
- **음식 친구:** 옷 대신 **맛**이 바뀌어요(6가지씩). 발 없이 슬라임처럼 통통 뛰어다녀요.
- **옷장:** 옷 고르기, 다 같이 입기, 우클릭 옷장 메뉴
- **찾기 심부름:** 항공권, 숙소, 지도, 쇼핑, 뉴스, 영상 검색을 열어 줘요(네이버/구글).
- **이웃 뭉치:** 같은 네트워크의 뭉치끼리 놀러 가요.
- **최근 고친 것:** 벽에 숨었을 때 말풍선이 화면 안으로 들어와요(v1.0.46). README 그림의 음식 친구들을 새 도트로 바꿨어요.

## 남은 일

- 이웃 뭉치를 실제 컴퓨터 두 대로 시험해 보지 못했어요.
- 사용자가 GitHub 설정에서 `social-preview.png`를 직접 올려야 해요(저장소 Settings → Social preview).

## v2.0.0 아이디어 (사용자와 이야기 중)

- **뭉치 마을 (추천):** 친구마다 집이 있고, 밤에는 각자 집에서 자고, 서로 놀러 가고 선물을 주고받아요. 마을에 장소가 늘어나요.
- 키우는 재미(기념일, 앨범, 성격), 계절과 날씨, 나만의 뭉치 만들기
- 같이 하면 좋은 것: 첫 실행 안내, 설정 창 정리(우클릭 메뉴가 길어요), README 새 단장
- 아직 정하지 않았어요. 사용자가 방향을 고르면 **시안부터** 보여 주세요.
