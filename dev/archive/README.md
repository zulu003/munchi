# 잠시 쉬는 친구들

뭉치에서 빼지만 언젠가 다시 쓸 수 있어서 남겨 두는 친구예요. 여기 있는 파일은 배포되지 않아요.

## 개구리 (2026-12-22 사용자 결정: 옷 만들기가 어려워서 새 친구 개로 바꾸고, 파일은 남겨요)

**아직 빼지 않았어요.** 새 친구의 이름은 "강아지"이고 그림과 코드는 `dev/next`에 들어왔어요(2026-12-22). 사용자가 강아지 완성 그림을 보고 좋다고 한 다음에 빼요. 아래 "개"는 모두 `강아지`로 적어요. 그 전 배포에는 개구리가 그대로 있어야 해요.

| 무엇 | 위치 |
| --- | --- |
| 그림 24개 | 지금은 `dev/next/skins/개구리*`, 뺀 다음에는 `dev/archive/개구리/skins/` |
| 그림 만드는 스크립트 | `dev/v2/make_frog_new_skins.py`, `frog_new_sian.py`, 시안 `frog_*_sian.py`, 옛 그림 `frog_orig/` |
| 동작과 대사 | `desktop_pet.pyw`에 그대로 둬요: `frog_tongue`, `frog_croak`, `frog_leap`, `frog_reach`, `PERSONA`·`LINES`·대화의 "개구리". 그림이 없으면 쓰이지 않아요 |
| 시험 | `dev/probes/probe_frog.py` (개구리를 되돌렸을 때만 돌려요) |

### 개가 완성되면

1. 개를 먼저 넣어요(그림, 버릇, 성격, 대사, 모드 그림).
2. `python dev/retire_friend.py 개구리` : 그림을 여기로 옮기고, 모드 그림과 예전 설치에 남은 그림을 정리해요. 이 컴퓨터에서 도는 펫은 안 건드려요. `release.py --save` 전에 실제 펫의 `skins/개구리*`와 모드 `skins.ts`에도 똑같이 반영해요. 안 하면 되살아나요.
3. 손으로 개구리를 개로 바꿀 곳:
   - `setup/Setup.cs`: `Files`의 `frog`, `Pets`의 `개구리`
   - `README.md`: 성격 줄, 그림 출처 / `zip설치/읽어주세요.txt`: 스킨 바꾸기, 그림 출처
   - `dev/readme_art.py`: `ORDER`, 행진 `cast`, 아이콘 `secret`, `skins`의 `rows` (그림도 다시 만들기)
   - `dev/probes/probe_parse.py`: "개구리 친구" / `probe_nofood.py`: `GONE`에 개구리 더하기 / `probe_closet_pick.py`: 아직 옷 없는 친구로 개구리를 쓰니 옷 없는 다른 친구로
   - `CLAUDE.md`: 친구 목록
4. `probe_nofood.py <펫 경로> 개구리`로 개구리를 쓰던 사람이 펭귄이 되는지 봐요.

### 되돌리려면

`python dev/retire_friend.py --back 개구리`, 그다음 `make_mod_skins.py`로 모드 그림을 다시 만들고 위 3번을 거꾸로 해요.
