import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import type { Mood, Pet, Pos } from '../types'

import { SKINS } from './skins'

// 뭉치: an orange pixel blob that watches the session work.

const PANE = 'pixel-pet'
const NAME = '뭉치'
// Read by the desktop pet (desktop_pet.pyw, in ~/.claude/pixel-pet) to mirror the mood.
const DESKTOP_STATE = '/.claude/pixel-pet/state.json'
const DESKTOP_SETTINGS = '/.claude/pixel-pet/settings.json'
const SLEEP_AFTER_MS = 5 * 60 * 1000

const pet = atom(
  { plugin: 'pixel-pet', key: 'pet' } as const,
  { mood: 'idle', note: '', xp: 0, pats: 0, lastActive: 0 },
  { shape: 'pet-1' },
)

const pos = atom(
  { plugin: 'pixel-pet', key: 'pos' } as const,
  { x: 16, dir: 1, step: 0 },
  { shape: 'pos-1' },
)

// The yard the pet walks in, in its own pixels; walking is reckoned for a pet PW wide
// and each skin is placed by its own size in a SLOT-tall strip.
// The strip above the prompt is the yard; the pane draws a smaller copy of it.
const YARD = 200
const PW = 20
const SLOT = 26
const MAX_X = YARD - PW
const TICK_MS = 220
// How far each mood walks per tick: 0 stands still.
const PACE: Record<Mood, number> = {
  idle: 1, thinking: 0, working: 2, happy: 1, party: 0, oops: 0, sleepy: 0, love: 0,
  angry: 0, cry: 0, star: 0, meh: 1, confused: 0, sneeze: 0, eat: 0,
}

const level = (xp: number) => Math.floor(Math.sqrt(xp / 4)) + 1
const xpFor = (lv: number) => (lv - 1) * (lv - 1) * 4
// XP the desktop pet earned (petting, snacks, play), read from its settings: the level counts both.
let deskXp = 0
const totalXp = (p: Pet) => p.xp + deskXp

const NOTES: Record<Mood, string> = {
  idle: '빈둥빈둥… 일 없나요?',
  thinking: '음… 생각 중',
  working: '열심히 돕는 중',
  happy: '다 끝났다! 뿌듯해요',
  party: '테스트 통과! 춤춰요',
  oops: '앗, 뭔가 실패했어요',
  sleepy: '쿨쿨… 조용해서 잠들었어요',
  love: '헤헤, 기분 좋아요',
  angry: '흥! 삐졌어요',
  cry: '훌쩍… 속상해요',
  star: '오! 새 일이다!',
  meh: '하암~ 심심해요',
  confused: '어라? 이게 뭐지?',
  sneeze: '에… 에에… 에취!',
  eat: '냠냠냠…',
}

const FACES: Record<Mood, string> = {
  idle: '(•ᴗ•)',
  thinking: '(・_・?)',
  working: '(•̀ᴗ•́)و',
  happy: '(^ᴗ^)',
  party: '\(^o^)/',
  oops: '(⊙_⊙)!',
  sleepy: '(-_-) zZ',
  love: '(♥ᴗ♥)',
  angry: '(╬ಠ益ಠ)',
  cry: '(ㅠ_ㅠ)',
  star: '(☆ᴗ☆)',
  meh: '(￣ー￣)',
  confused: '(・・?)',
  sneeze: '(>ε<)!',
  eat: '(˘ڡ˘)',
}

const TEST_COMMAND = /\b(test|pytest|jest|vitest|mocha|cargo test|go test|npm t)\b/

// ---------- drawing ----------

const ORANGE = '#E07B53'
const SHADE = '#B85C3A'
const INK = '#2B1D16'
const PINK = '#F2A0A8'
const LIGHT = '#CFC8C2'

type Px = [number, number, number?, number?, string?]

const rects = (list: Px[], color: string) =>
  list
    .map(([x, y, w = 1, h = 1, c]) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${c ?? color}"/>`)
    .join('')

const OY = 4 // room above the body for hats, hearts, Zzz

const feet = (step: number): Px[] =>
  step % 2 === 0
    ? [[6, OY + 12, 2, 2], [9, OY + 12, 1, 2], [14, OY + 12, 1, 1], [16, OY + 12, 2, 1]]
    : [[6, OY + 12, 2, 1], [9, OY + 12, 1, 1], [14, OY + 12, 1, 2], [16, OY + 12, 2, 2]]

const body = (step: number): string =>
  rects(
    [
      [7, OY + 1, 10, 1],
      [5, OY + 2, 14, 1],
      [4, OY + 3, 16, 8],
      [5, OY + 11, 14, 1],
      // arms
      [2, OY + 7, 2, 2],
      [20, OY + 7, 2, 2],
      ...feet(step),
    ],
    ORANGE,
  ) + rects([[5, OY + 10, 14, 1]], SHADE)

const face = (mood: Mood): string => {
  const y = OY + 5
  switch (mood) {
    case 'happy':
    case 'party':
      return (
        rects(
          [
            [7, y + 1], [8, y], [9, y + 1],
            [14, y + 1], [15, y], [16, y + 1],
            [10, y + 4, 4, 1],
          ],
          INK,
        ) + rects([[11, y + 5, 2, 1]], PINK) + rects([[5, y + 3, 2, 1], [17, y + 3, 2, 1]], PINK)
      )
    case 'oops':
      return (
        rects([[7, y - 1, 3, 3], [14, y - 1, 3, 3], [11, y + 4, 2, 2]], INK) +
        rects([[7, y - 1], [14, y - 1]], '#FFFFFF')
      )
    case 'sleepy':
      return rects([[7, y + 1, 3, 1], [14, y + 1, 3, 1], [11, y + 4, 2, 1]], INK)
    case 'love':
      return (
        rects([[7, y, 1, 1], [9, y, 1, 1], [7, y + 1, 3, 1], [8, y + 2]], '#E5485F') +
        rects([[14, y, 1, 1], [16, y, 1, 1], [14, y + 1, 3, 1], [15, y + 2]], '#E5485F') +
        rects([[5, y + 3, 2, 1], [17, y + 3, 2, 1]], PINK) +
        rects([[10, y + 4], [11, y + 5, 2, 1], [13, y + 4]], INK)
      )
    case 'working':
    case 'thinking':
      return rects([[8, y + 1, 2, 1], [15, y + 1, 2, 1], [11, y + 4, 2, 1]], INK)
    default:
      return `<g class="eyes">${rects([[8, y, 2, 2], [14, y, 2, 2]], INK)}</g>` + rects([[11, y + 4, 2, 1]], INK)
  }
}

const extras = (mood: Mood, lv: number): string => {
  let out = ''
  // level gear
  if (lv >= 6) {
    out += rects([[9, OY - 2, 6, 2], [9, OY - 3], [11, OY - 3, 2, 1], [14, OY - 3]], '#F4C542')
    out += rects([[11, OY - 2, 2, 1]], '#E5485F')
  } else if (lv >= 3) {
    out += rects([[11, OY - 2, 1, 3], [9, OY - 3, 2, 1], [12, OY - 4, 2, 2]], '#5FAE4E')
  }
  // mood props
  if (mood === 'working') out += `<g class="drop">${rects([[20, OY + 1, 1, 2]], '#7FC4F0')}</g>`
  if (mood === 'thinking') out += `<g class="dots">${rects([[17, 1], [19, 1], [21, 1]], LIGHT)}</g>`
  if (mood === 'oops') out += rects([[21, 0, 1, 3], [21, 4]], '#F4C542')
  if (mood === 'sleepy') out += `<text class="z" x="18" y="3" font-size="4" font-family="monospace" fill="${LIGHT}">z</text>`
  if (mood === 'love') out += `<g class="heart">${rects([[19, 1], [21, 1], [19, 2, 3, 1], [20, 3]], '#E5485F')}</g>`
  if (mood === 'party' || mood === 'star') out += `<g class="dots">${rects([[1, 2], [19, 3], [3, 0], [17, 0]], '#F4C542')}</g>`
  if (mood === 'angry') out += rects([[15, OY], [17, OY], [14, OY + 1, 2, 1], [17, OY + 1, 2, 1], [14, OY + 3, 2, 1], [17, OY + 3, 2, 1], [15, OY + 4], [17, OY + 4]], '#E5485F')
  if (mood === 'cry') out += `<g class="drop">${rects([[5, OY + 12], [15, OY + 12]], '#7FC4F0')}</g>`
  if (mood === 'confused') out += `<text class="z" x="16" y="5" font-size="6" font-family="monospace" font-weight="bold" fill="#F4C542">?</text>`
  if (mood === 'meh') out += `<g class="dots">${rects([[18, OY + 8], [19, OY + 6]], LIGHT)}</g>`
  if (mood === 'sneeze') out += `<g class="dots">${rects([[19, OY + 9, 2, 1], [19, OY + 11, 2, 1]], LIGHT)}</g>`
  if (mood === 'eat') out += `<g class="drop">${rects([[13, OY + 14], [15, OY + 15]], '#F4C542')}</g>`
  return out
}

const ANIM: Record<Mood, string> = {
  idle: 'breathe 2.4s ease-in-out infinite',
  thinking: 'sway 1.6s ease-in-out infinite',
  working: 'jitter .35s steps(2) infinite',
  happy: 'hop .6s ease-in-out 3',
  party: 'hop .45s ease-in-out infinite',
  oops: 'shake .12s linear 6',
  sleepy: 'breathe 4s ease-in-out infinite',
  love: 'hop 1s ease-in-out infinite',
  angry: 'shake .15s linear infinite',
  cry: 'breathe 1.2s ease-in-out infinite',
  star: 'hop .45s ease-in-out infinite',
  meh: 'breathe 3s ease-in-out infinite',
  confused: 'sway 1.6s ease-in-out infinite',
  sneeze: 'jitter .2s steps(2) infinite',
  eat: 'jitter .5s steps(2) infinite',
}

// Which drawing of the bear each mood wears.
const LOOK: Record<Mood, string> = {
  idle: 'base', thinking: 'base', working: 'base', happy: 'happy', party: 'happy',
  oops: 'oops', sleepy: 'sleepy', love: 'love', angry: 'angry', cry: 'cry', star: 'star',
  meh: 'meh', confused: 'confused', sneeze: 'sneeze', eat: 'eat',
}

const bear = (mood: Mood, step: number, walking: boolean) => {
  const looks = (SKINS[skinName] ?? SKINS['곰돌이'] ?? Object.values(SKINS)[0])?.looks ?? {}
  const frames = looks[LOOK[mood]] ?? looks.base ?? ['']
  // chewing: the two eating pictures take turns
  if (mood === 'eat' && frames.length === 2) return `<g class="ca">${frames[0]}</g><g class="cb">${frames[1]}</g>`
  return frames[walking && frames.length > 1 ? 1 + (step % (frames.length - 1)) : 0]
}

// The skin the desktop pet wears, read from its settings file now and then.
let skinName = '곰돌이'

// at: where the pet stands in the yard; null draws it alone.
const svg = (mood: Mood, lv: number, at: Pos | null, yard = YARD) => {
  const sz = (SKINS[skinName] ?? SKINS['곰돌이'])?.size ?? PW
  const width = at === null ? SLOT : yard
  const x = at === null ? Math.round((SLOT - sz) / 2) : Math.round((at.x * (yard - sz)) / MAX_X)
  const flip = at !== null && at.dir < 0 ? ` transform="translate(${sz} 0) scale(-1 1)"` : ''
  const step = at === null ? 0 : at.step
  const ground = at === null ? '' : rects([[0, OY + SLOT, yard, 1]], '#3A2F2A')
  const walking = at !== null && PACE[mood] > 0
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${OY + SLOT + (at === null ? 0 : 1)}" shape-rendering="crispEdges">
<style>
.pet{transform-origin:${sz / 2}px ${sz}px;animation:${ANIM[mood]}}
.eyes{transform-origin:12px ${OY + 6}px;animation:blink 4s infinite}
.drop{animation:fall 1s linear infinite}
.ca{animation:ca .5s steps(1) infinite}
.cb{animation:cb .5s steps(1) infinite}
@keyframes ca{50%{opacity:0}}
@keyframes cb{0%{opacity:0}50%{opacity:1}}
.dots,.heart,.z{animation:float 1.6s ease-in-out infinite}
@keyframes breathe{50%{transform:scaleY(.95)}}
@keyframes sway{50%{transform:rotate(-4deg)}}
@keyframes jitter{50%{transform:translateX(.4px)}}
@keyframes hop{50%{transform:translateY(-2px)}}
@keyframes shake{25%{transform:translateX(-.6px)}75%{transform:translateX(.6px)}}
@keyframes blink{0%,94%,100%{transform:scaleY(1)}97%{transform:scaleY(.1)}}
@keyframes fall{from{transform:translateY(0);opacity:1}to{transform:translateY(3px);opacity:0}}
@keyframes float{50%{transform:translateY(-1px)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
</style>
${ground}<g transform="translate(${x} 0)"><g${flip}><g transform="translate(0 ${OY + SLOT - sz})"><g class="pet">${bear(mood, step, walking)}</g></g></g><g transform="translate(0 ${SLOT - sz})">${extras(mood, lv)}</g></g>
</svg>`
}

// ---------- behaviour ----------

let running = 0
// What the pet saw, for the pet_debug tool.
const diag: Record<string, unknown> = { renders: {} as Record<string, number> }
const seen = (what: string, extra?: Record<string, unknown>) => {
  const r = diag.renders as Record<string, number>
  r[what] = (r[what] ?? 0) + 1
  if (extra) diag[what] = extra
}
let moodTicket = 0
let failsInARow = 0
let turnStartedAt = 0
let lastDoneAt: number | null = null
// Claude asked the person something (a permission prompt) and is waiting: since when, for what
let waitingSince: number | null = null
let waitingTool = ''
const stopWaiting = () => {
  waitingSince = null
  waitingTool = ''
}
let lastTook = 0
let recentPats: number[] = []

async function setMood($: EngineInterface, mood: Mood, note?: string, backAfterMs?: number, then?: Mood) {
  const ticket = ++moodTicket
  const now = await $.clock.now()
  await update($, pet, (p): Pet => ({ ...p, mood, note: note ?? NOTES[mood], lastActive: now }))
  if (backAfterMs !== undefined) {
    $.clock.after(backAfterMs, () => {
      if (ticket !== moodTicket) return
      if (then) {
        void setMood($, then, undefined, then === 'thinking' ? undefined : 3000)
        return
      }
      void update($, pet, (p): Pet => ({
        ...p,
        mood: running > 0 ? 'working' : 'idle',
        note: running > 0 ? p.note : NOTES.idle,
      }))
    })
  }
}

async function gainXp($: EngineInterface, amount: number) {
  const before = level(totalXp(await read($, pet)))
  await update($, pet, (p): Pet => ({ ...p, xp: p.xp + amount }))
  const p = await read($, pet)
  await $.store.set('xp', p.xp)
  const after = level(totalXp(p))
  if (after > before) {
    $.ui.toast(`${NAME}가 레벨 ${after}이 됐어요!`)
    await setMood($, 'party', `레벨 업! 이제 Lv.${after}`, 5000)
  }
}

async function pat($: EngineInterface) {
  const now = await $.clock.now()
  recentPats = [...recentPats.filter(t => now - t < 10_000), now]
  if (recentPats.length >= 6) {
    recentPats = []
    await setMood($, 'angry', '그만 만져! 털 다 빠지겠어요 흥!', 4000)
    return
  }
  await update($, pet, (q): Pet => ({ ...q, pats: q.pats + 1 }))
  const q = await read($, pet)
  await $.store.set('pats', q.pats)
  await setMood($, 'love', `헤헤, 쓰다듬어 준 지 ${q.pats}번째`, 4000)
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    const savedXp = Number((await $.store.get('xp')) ?? 0)
    const savedPats = Number((await $.store.get('pats')) ?? 0)
    const now = await $.clock.now()
    await update($, pet, (p): Pet => ({ ...p, xp: savedXp, pats: savedPats, mood: 'idle', note: NOTES.idle, lastActive: now }))

    diag.startedAt = new Date().toISOString()
    await $.command.register({ name: 'pet', description: `${NAME} 펫 창 열기` })
    await $.tool.register({
      name: 'pet_debug',
      description: 'pixel-pet mod diagnostics: what the pet has drawn and seen.',
    })

    $.clock.every(TICK_MS, async () => {
      const { mood } = await read($, pet)
      const pace = PACE[mood]
      if (pace === 0) return
      await update($, pos, (q): Pos => {
        // now and then stop to look around, or turn back
        if (Math.random() < 0.06) return { ...q, dir: q.dir > 0 ? -1 : 1 }
        if (mood === 'idle' && Math.random() < 0.25) return q
        let x = q.x + q.dir * pace
        let dir = q.dir
        if (x <= 0 || x >= MAX_X) {
          x = Math.max(0, Math.min(MAX_X, x))
          dir = q.dir > 0 ? -1 : 1
        }
        return { x, dir, step: q.step + 1 }
      })
    })

    // Share the pet's mood with the desktop pet program, when it changes.
    const home = ((await $.env.get('USERPROFILE')) ?? (await $.env.get('HOME')) ?? '').split('\\').join('/')
    let shared = ''
    $.clock.every(500, async () => {
      const p = await read($, pet)
      const out = JSON.stringify({ mood: p.mood, note: p.note, level: level(totalXp(p)), xp: p.xp, doneAt: lastDoneAt, took: lastTook,
        waitingSince, waitingTool })
      if (out === shared) return
      shared = out
      if (home) await $.fs.write(home + DESKTOP_STATE, out)
    })

    $.clock.every(3000, async () => {
      if (!home) return
      try {
        const saved = JSON.parse(await $.fs.read(home + DESKTOP_SETTINGS)) as { skin?: string | null; look?: string | null; desk_xp?: number }
        deskXp = Number(saved.desk_xp ?? 0) || 0
        const name = (saved.look ?? saved.skin ?? '').replace(/\.png$/, '')
        if (name in SKINS && name !== skinName) {
          skinName = name
          await update($, pos, (q): Pos => ({ ...q }))  // redraw with the new skin
        }
      } catch {
        // no desktop pet here: keep the bear
      }
    })

    // Left alone, the pet amuses itself now and then.
    $.clock.every(20_000, async () => {
      const p = await read($, pet)
      if (running > 0 || p.mood !== 'idle' || Math.random() > 0.3) return
      const pick = (['meh', 'sneeze', 'confused', 'star'] as const)[Math.floor(Math.random() * 4)] ?? 'meh'
      const say = {
        meh: '하암~ 심심해요',
        sneeze: '에… 에에… 에취!',
        confused: '어라? 뭐 하려고 했더라…',
        star: '♪ 룰루~ 혼자 춤추기',
      }[pick]
      await setMood($, pick, say, 3500)
    })

    $.clock.every(30_000, async () => {
      const p = await read($, pet)
      const quiet = (await $.clock.now()) - p.lastActive
      if (running === 0 && p.mood === 'idle' && quiet > SLEEP_AFTER_MS) {
        await update($, pet, (q): Pet => ({ ...q, mood: 'sleepy', note: NOTES.sleepy }))
      }
    })

    return next(e)
  })

  on('tool.run', { tool: 'mcp__pixel-pet__pet_debug' }, async $ => {
    const p = await read($, pet)
    const at = await read($, pos)
    return { result: JSON.stringify({ ...diag, pet: p, pos: at }, null, 1) }
  })

  on('command.run', { command: 'pet' }, async $ => {
    await $.ui.open({ id: PANE, title: NAME })
    return { text: `${NAME} 창을 열었어요.` }
  })

  // A permission prompt is up: a person is asked. The desktop pet comes to say so if
  // nobody answers for a while. The wait ends when the tool starts, or is refused.
  on('classic.PermissionRequest', async ($, e, next) => {
    waitingSince = await $.clock.now()
    waitingTool = String(e.tool_name ?? '').split('__').pop() ?? ''
    await setMood($, 'confused', '허락이 필요해요!')
    return next(e)
  }).catch(($, e, next) => next(e))
  for (const tool of ['Bash', 'Edit', 'Write', 'MultiEdit', 'NotebookEdit']) {
    on('tool.run', { tool }, async ($, e, next) => {
      stopWaiting()
      return next(e)
    })
  }
  on('classic.PostToolUse', async ($, e, next) => {
    stopWaiting()
    return next(e)
  })
  on('classic.PostToolUseFailure', async ($, e, next) => {
    stopWaiting()
    return next(e)
  })
  on('classic.PermissionDenied', async ($, e, next) => {
    stopWaiting()
    return next(e)
  })

  on('prompt.submit', async ($, e, next) => {
    stopWaiting()
    turnStartedAt = await $.clock.now()
    const before = (await read($, pet)).mood
    if (before === 'sleepy') await setMood($, 'meh', '하암… 깼어요. 뭐 해요?', 1800, 'thinking')
    else await setMood($, 'star', undefined, 1500, 'thinking')
    return next(e)
  }).catch(($, e, next) => next(e))

  // The pet never stands in the way of real work: any failure of its own
  // falls through to the tool as if the pet were not there.
  on('tool.call', async ($, e, next) => {
    running += 1
    await setMood($, 'working', `${e.tool.split('__').pop()} 돕는 중…`)
    let ran
    try {
      ran = await next(e)
    } finally {
      running -= 1
      stopWaiting()
    }
    const failed = ran.deny !== undefined || ran.isError === true
    const command = e.tool === 'Bash' ? String((e as { command?: string }).command ?? '') : ''
    failsInARow = failed ? failsInARow + 1 : 0
    if (ran.deny !== undefined) {
      await setMood($, 'confused', `어라? ${e.tool}은 못 하게 막혔어요`, 4000)
    } else if (failsInARow >= 3) {
      await setMood($, 'cry', `훌쩍… ${failsInARow}번째 실패예요`, 5000)
    } else if (failed) {
      await setMood($, 'oops', `앗, ${e.tool}에서 문제가 생겼어요`, 4000)
    } else if (TEST_COMMAND.test(command)) {
      await setMood($, 'party', undefined, 5000)
    }
    await gainXp($, 1)
    return ran
  }).catch(($, e, next) => next(e))

  on('turn.complete', async ($, e, next) => {
    stopWaiting()
    // tell the desktop pet how long the turn took: a long one gets a "done!" run
    const now = await $.clock.now()
    if (turnStartedAt > 0) {
      lastDoneAt = now
      lastTook = Math.round((now - turnStartedAt) / 1000)
      turnStartedAt = 0
    }
    const p = await read($, pet)
    if (!['oops', 'party', 'cry', 'confused', 'angry'].includes(p.mood)) {
      await setMood($, 'happy', undefined, 6000)
    }
    return next(e)
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const els = $.ui.resolve(e)
    const { Box, Text, Button } = els
    const p = await read($, pet)
    const lv = level(totalXp(p))
    const at = await read($, pos)
    const alt = `${NAME}: ${p.note}`
    // Svg is the desktop's; elsewhere the pet is a little text face.
    const picture = (width: number, walking: boolean) =>
      'Svg' in els ? (
        <els.Svg source={svg(p.mood, lv, walking ? at : null, 64)} alt={alt} width={width} />
      ) : (
        <Text color="#E07B53">{FACES[p.mood]}</Text>
      )

    if (e.props.placement === 'widget') {
      return picture(72, false)
    }

    const from = xpFor(lv)
    const to = xpFor(lv + 1)
    const filled = Math.round(((totalXp(p) - from) / (to - from)) * 10)
    const bar = '■'.repeat(filled) + '□'.repeat(10 - filled)

    return (
      <Box flexDirection="column" alignItems="center" gap={1}>
        {picture(360, true)}
        <Text bold>
          {NAME} · Lv.{lv}
        </Text>
        <Text>{p.note}</Text>
        <Text dimColor>
          {bar} {totalXp(p) - from}/{to - from}
        </Text>
        <Box flexDirection="row" gap={1}>
          <Button
            key="pat"
            label="쓰다듬기"
            onPress={() => pat($)}
          />
          <Button
            key="snack"
            label="간식 주기"
            onPress={async () => {
              await setMood($, 'eat', '냠냠냠… 맛있어요', 3000, 'happy')
              await gainXp($, 2)
            }}
          />
        </Box>
        <Text dimColor>쓰다듬은 횟수 {p.pats}</Text>
      </Box>
    )
  })

  // The pet's home: walking along the top of the prompt box. A click pats it.
  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    seen('band', { surface: e.surface, hasSurvey: e.props.hasSurvey, isCollapsed: e.props.isCollapsed, isWorking: e.props.isWorking })
    if (e.props.hasSurvey) return next(e)
    const els = $.ui.resolve(e)
    const p = await read($, pet)
    const lv = level(totalXp(p))
    if (!('Svg' in els)) {
      const { Text } = els
      const at = await read($, pos)
      return <Text color="#E07B53">{' '.repeat(Math.round(at.x / 6))}{FACES[p.mood]} {p.note}</Text>
    }
    const at = await read($, pos)
    return (
      <els.Box flexDirection="column">
        <els.Svg source={svg(p.mood, lv, at)} alt={`${NAME}: ${p.note}`} width={480} height={46} />
        <els.Text dimColor>{FACES[p.mood]} {p.note}</els.Text>
      </els.Box>
    )
  })
}
