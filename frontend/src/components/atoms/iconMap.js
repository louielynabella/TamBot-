import {
  Activity, ArrowLeftRight, BatteryLow, BatteryMedium, Check, ChevronDown, ChevronLeft,
  ChevronRight, CircleCheck, CircleX, Clock, Cpu, Delete, Download, Ellipsis, Eye, Funnel,
  Globe, House, Image, Info, Keyboard, Link, List, Lock, LogOut, Mic, Monitor, Pause, Pencil,
  Moon, Pill, Play, Plug, Plus, Repeat, ScanBarcode, Search, Shield, Sparkles, Square, Sun, Trash2, TriangleAlert,
  Upload, User, Volume2, Wifi, X,
} from 'lucide-react'

// Names match the icon sheet (design/05). Lucide stands in for Icon/General: same 24 px grid, 2 px stroke.
export const ICONS = {
  scan: ScanBarcode, search: Search, mic: Mic, volume: Volume2, back: ChevronLeft,
  next: ChevronRight, down: ChevronDown, home: House, check: CircleCheck, tick: Check,
  warning: TriangleAlert, error: CircleX, x: X, info: Info, plug: Plug, battery: BatteryMedium,
  batteryLow: BatteryLow, pill: Pill, globe: Globe, play: Play, pause: Pause, stop: Square,
  plus: Plus, edit: Pencil, trash: Trash2, filter: Funnel, list: List, activity: Activity,
  link: Link, image: Image, upload: Upload, lock: Lock, user: User, logout: LogOut,
  monitor: Monitor, clock: Clock, swap: ArrowLeftRight, keyboard: Keyboard, eye: Eye,
  shield: Shield, more: Ellipsis, wifi: Wifi, cpu: Cpu, download: Download, repeat: Repeat,
  backspace: Delete, sun: Sun, moon: Moon, sparkles: Sparkles,
}

export const ICON_NAMES = Object.keys(ICONS)
