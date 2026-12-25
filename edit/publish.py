"""Title, description, chapters (Korean and English), tags -> out/youtube.md, out/timeline.txt (all numbers come from the training logs)"""
import json, os, math
def start(o):
    """YouTube chapters use whole seconds: the first one inside the shot, or the one before it if that would cut off the first word"""
    up = math.ceil(o['t0']); return up if o['vo'] and up <= o['t0'] + o['vo'][0][1] else int(o['t0'])
R = os.path.abspath(os.path.dirname(__file__) + '/..'); C = {o['shot']: start(o) for o in json.load(open(R + '/edit/cut.json'))}; T = json.load(open(R + '/edit/stats.json'))['total']; f = lambda t: '%d:%02d' % (t // 60, t % 60)
CH = [('o1', '실력 없는 자동차', 'No wings, no pilot, no skill'), ('c1', '테슬라의 하늘을 나는 로드스터', "Tesla's flying Roadster, rebuilt in 3D"), ('n1', 'AI는 무엇을 보고 배우나', 'What the AI sees and how it learns'),
      ('h1', '과제 1. 호버링', 'Task 1: Hover'), ('r1', '과제 2. 벽 타기', 'Task 2: Wall ride'), ('f1', '과제 3. 킥플립', 'Task 3: Kickflip'), ('g1', '과제 4. 차보다 좁은 건물 틈', 'Task 4: A gap narrower than the car'),
      ('s1', '과제 5. 구멍 찾기', 'Task 5: Fit through the holes'), ('p1', '과제 6. 평행주차', 'Task 6: Parallel parking'), ('z1', f"차 {T['crashes'] // 10000}만 대가 떨어진 결과", f"After {T['crashes'] / 1e6:.1f} million crashes")]
KO, EN = ('\n'.join(f(C[c[0]]) + ' ' + c[k] for c in CH) for k in (1, 2))
open(R + '/out/timeline.txt', 'w').write(f'[한국어]\n{KO}\n\n[English]\n{EN}\n')
open(R + '/out/youtube.md', 'w').write(f"""# 제목 (하나 고르기)

1. 차 {T['crashes'] // 1000000}00만 대를 추락시키며 AI에게 비행을 가르쳤습니다
2. 하늘을 나는 자동차를 AI에게 맡겨봤다
3. 날개 없는 차에 AI를 태웠더니 생긴 일

# 설명

테슬라가 공개한 하늘을 나는 로드스터를 3D 물리 시뮬레이션으로 재현하고, 강화학습 AI에게 운전을 맡겼습니다.
조종법은 한 번도 가르치지 않았습니다. 잘하면 점수를 주고, 박으면 뺏었을 뿐입니다.
벽 타기, 킥플립, 건물 틈 통과, 구멍 찾기, 그리고 평행주차까지 도전합니다.

{KO}

■ 훈련 기록 (실제 로그 합계)
· 추락 {T['crashes']:,}번 / 비행 {T['flights']:,}번 / {T['gens']:,}세대 / 시뮬레이션 비행시간 약 {T['days']:.0f}일
· 한 세대에 512대. 차끼리는 서로 통과하는 분신입니다.
· 물리 계산 초당 240번, AI 판단 초당 30번. 신경망 입력 60개, 출력 12개. PPO 알고리즘.
· 몇몇 장면은 같은 AI의 비행 여러 개를 시간차를 두고 겹쳐 보여줍니다. 화면에 표시했습니다.

■ 알려드립니다
· 테슬라와 무관한 개인 제작 영상입니다. 실제 차량이나 시연 영상은 나오지 않으며, 모든 화면은 직접 만든 3D입니다.
· 무게, 뒤 노즐 추력, 탱크, 팬 다운포스는 공개된 제원을 따랐고, 바닥·옆구리 노즐의 힘은 추정값입니다.
· 내레이션은 제 목소리를 학습한 합성 음성입니다. (Built with Fish Audio)
· 음악과 효과음은 직접 합성했습니다.
· 실제 도로에서 따라 하지 마세요. 따라 할 수도 없습니다.

■ 참고 자료
· Electrek: electrek.co/2026-10-15/an-updated-technical-look-at-teslas-kick-flipping-0-60-in-1s-next-gen-roadster/
· EVXL: evxl.co/2026/10/23/tesla-roadster-stunts-physics-engineering-explained-base-car/
· Drive Tesla Canada: driveteslacanada.ca/news/tesla-roadster-specifications-new-details-2026/
· Wikipedia: en.wikipedia.org/wiki/Tesla_Roadster_(second_generation)

# 영어 타임라인 (영어 설명란용)

{EN}

# 태그

강화학습, 인공지능, AI, 로드스터, 하늘을 나는 자동차, 시뮬레이션, 물리엔진, 신경망, 블렌더, 3D, PPO, 머신러닝

# 업로드 설정

· 합성 콘텐츠 표시: 유튜브 업로드 화면의 '변경되거나 합성된 콘텐츠' 항목에서 '예' 권장 (실제와 비슷한 3D 장면, 합성 음성)
· 자막 파일: out/subtitles_ko.srt (화면에도 자막이 들어 있으므로 선택 사항)
· 썸네일: out/thumbnail.png
"""); print(open(R + '/out/youtube.md').read()[400:1100])
