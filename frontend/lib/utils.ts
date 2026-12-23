import { clsx, type ClassValue } from "clsx"
import { twMerge } from "tailwind-merge"

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

/** App Store reviews carry a full UTC timestamp, sample files only a day. Both become YYYY-MM-DD. */
export const dayOf = (date: string) => date.slice(0, 10)

/**
 * Case-insensitive form for searching. Matches Python's str.casefold(), which the backend uses for
 * the CSV export, so both find the same tasks ("ß" = "SS", "ς" = "Σ", and "ı" stays apart from "i").
 */
export const foldCase = (text: string) =>
  Array.from(text, (c) => (c === 'ı' ? c : Array.from(c.toLowerCase().toUpperCase(), (u) => u.toLowerCase()).join(''))).join('')
