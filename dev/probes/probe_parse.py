src = open(__import__("os").path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw"), encoding="utf-8-sig").read()
src = src.replace('kernel32.CreateMutexW(None, False, "pixel-pet-munchi")', 'None').replace("    sys.exit(0)", "    pass", 1).replace('if __name__ == "__main__":', 'if False:')
g = {"__name__": "probe", "__file__": __import__("os").path.expanduser(r"~/.claude/pixel-pet/desktop_pet.pyw")}; exec(compile(src, "pet", "exec"), g)
cases = {
 "간식": ("snack", None), "간식 줘": ("snack", None), "배고파": ("snack", None), "사과 줘": ("snack", None),
 "공": ("ball", None), "공 던져 줘": ("ball", None), "공부할래": ("focus", None), "파티!": ("party", None),
 "춤춰": ("dance", None), "같이 춤춰": ("play", "dance"), "따라와": ("follow", None), "이리 와": ("follow", None),
 "재워": ("sleep", None), "잘 자": ("sleep", None),
 "친구 토끼": ("friend", "토끼.png"), "토끼 친구 불러": ("friend", "토끼.png"), "친구 불러": ("friend", None),
 "멍멍이 친구": ("friend", "강아지.png"), "개구리 친구": ("friend", "개구리.png"), "친구 보내": ("friend_off", None),
 "수다 떨어": ("play", "chat"), "싸워": ("play", "fight"), "화해해": ("makeup", None), "미안해": ("makeup", None),
 "술래잡기": ("play", "tag"), "낮잠 자자": ("play", "nap"), "코 인사": ("play", "boop"), "등 넘기": ("play", "leap"),
 "타이머 40": ("focus", 40), "타이머 40분": ("focus", 40), "집중 1시간": ("focus", 60), "집중 한 시간 반": ("focus", 90),
 "타이머": ("focus", None), "쉬자 10": ("rest", 10), "휴식 15분": ("rest", 15), "5분 더": ("timer_more", 5),
 "10분 더 해 줘": ("timer_more", 10), "남은 시간": ("timer_left", None), "얼마나 남았어?": ("timer_left", None),
 "타이머 꺼": ("timer_off", None), "타이머 그만": ("timer_off", None),
 "방해금지 1시간": ("dnd", 60), "방해 금지 30분": ("dnd", 30), "방해금지": ("dnd", 60), "방해금지 꺼": ("dnd", 0),
 "조용히 해": ("dnd", 60), "방해금지 계속": ("dnd", None),
 "스킨 식빵": ("skin", "식빵.png"), "고양이로 변신": ("skin", "고양이.png"),
 "창 돌려놔": ("give_back", None), "장난쳐": ("prank", None), "숨바꼭질": ("prank", "hide"),
 "클로드 열어": ("claude", None), "귀여워": ("pat", None), "안녕": ("chat_hello", None), "고마워": ("chat_thanks", None),
 "지금 몇 시야": ("chat_time", None), "너 이름이 뭐야": ("chat_name", None), "뭐해?": ("chat_doing", None),
 "?": ("help", None),
 "알림": ("remind_list", None), "알림 목록": ("remind_list", None), "알림 2번 취소": ("remind_cancel", 2), "알림 다 지워": ("remind_cancel", "all"),
 "할 일 보고서 쓰기": ("todo_add", "보고서 쓰기"), "메모 교수님께 메일": ("todo_add", "교수님께 메일"), "우유 사기 메모해 줘": ("todo_add", "우유 사기"),
 "할 일": ("todo_list", None), "할일 뭐야?": ("todo_list", None), "1번 끝": ("todo_done", 1), "2번 완료": ("todo_done", 2), "할 일 다 지워": ("todo_clear", None),
 "3*45+12": ("calc", "3*45+12 = 147"), "100/8": ("calc", "100/8 = 12.5"), "2^10": ("calc", "2^10 = 1,024"), "1.5시간은 몇 분?": ("calc", "1.5시간은 90분이에요"),
 "오늘 얼마나 집중했어?": ("focus_log", None), "집중 기록": ("focus_log", None),
 "바로가기 과제 D:/work/docs": ("shortcut_add", ("과제", "D:/work/docs")), "바로가기": ("shortcut_list", None), "바로가기 과제 지워": ("shortcut_del", "과제"),
 "다운로드 열어": ("open", "다운로드"), "과제 폴더 열어 줘": ("open", "과제 폴더"), "열어 https://naver.com": ("open", "https://naver.com"),
 "클로드한테 파이썬 리스트 정렬하는 법 물어봐": ("ask_claude", "파이썬 리스트 정렬하는 법"), "방해금지 켜": ("dnd", 60),
 "타이머 켜": ("focus", None), "뭐 할 수 있어?": ("help", None), "블라블라": ("unknown", None),
}
bad = 0
for text, want in cases.items():
    got = g["parse_command"](text)
    if got != want:
        bad += 1; print(f"MISMATCH {text!r}: got {got}, want {want}")
print(f"{len(cases) - bad}/{len(cases)} ok")
