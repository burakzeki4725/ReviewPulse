import { clsx, type ClassValue } from "clsx"
import { twMerge } from "tailwind-merge"

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

/** App Store reviews carry a full UTC timestamp, sample files only a day. Both become YYYY-MM-DD. */
export const dayOf = (date: string) => date.slice(0, 10)
