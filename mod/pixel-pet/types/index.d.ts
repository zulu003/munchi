export type Mood =
  | 'idle' | 'thinking' | 'working' | 'happy' | 'party' | 'oops' | 'sleepy' | 'love'
  | 'angry' | 'cry' | 'star' | 'meh' | 'confused' | 'sneeze' | 'eat'

export type Pet = {
  mood: Mood
  note: string
  xp: number
  pats: number
  lastActive: number
}

export type Pos = { x: number; dir: number; step: number }

declare module 'claude-code' {
  interface PluginState {
    'pixel-pet': { pet: Shaped<Pet>; pos: Shaped<Pos> }
  }
}
