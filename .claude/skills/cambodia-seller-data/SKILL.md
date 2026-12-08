---
name: cambodia-seller-data
description: Background on how Cambodian online sellers write prices, dates, phone numbers and names in their spreadsheets (USD/riel mixing, ៛, day-first dates, 0/+855 phones, Khmer text). Use when deciding what a messy value means, guessing a missing currency, judging whether a phone number or date is plausible, or adding a new format to the parsing rules.
---

# How Cambodian seller data is usually written

Use this to interpret values; the cleaning rules themselves are in `CLAUDE.md`.

## Money

- Two currencies are used side by side. USD for most goods and anything imported;
  riel (KHR) for small amounts, local food, delivery fees and change.
- The everyday rate is about **4,000 riel = $1** (it moves only slightly). Use it to
  judge a bare number in a mixed column: a delivery fee of `5000` is riel (about
  $1.25); an order total of `18` is dollars (18 riel would be worth less than half a cent).
- Riel amounts are almost always whole and usually multiples of 100; there are no
  riel coins in use. A riel amount with decimals is suspicious.
- Riel spellings: `៛` (before or after the number), `riel`, `riels`, `KHR`, `R`,
  Khmer `រៀល`. Dollar spellings: `$`, `USD`, `US$`, `dollar`, Khmer `ដុល្លារ`.
- Thousands are written with commas (`4,000៛`); some people use a dot (`4.000៛`) or a
  space (`4 000៛`), which is easy to misread as a decimal.

## Dates

- Day-first is normal: `05/12/2026` is 5 December. Month-first appears only in exports
  from US-made apps, usually alongside values like `12/31/2026` that give it away.
- Order exports often add a time: `05/12/2026 14:30` or `2026-12-05T14:30:00`.
- Khmer month names and the Buddhist era year (2026 + 544 = 2570) appear occasionally
  in hand-typed sheets.

## Phone numbers

- National format starts with `0`: `012 345 678` (mobile, 8 digits after the 0) or
  `097 123 4567` (9 digits after the 0). International: `+855` without the 0.
- Mobile numbers start with `01x`, `03x`, `06x`, `07x`, `08x` or `09x` (for example
  `012`, `071`, `088`, `097`). Phnom Penh landlines start with `023`.
- People write `+855 (0)12 ...`, `855 12 ...`, `012-345-678`, or digits in Khmer
  numerals `០១២ ៣៤៥ ៦៧៨` (០ to ៩ map to 0 to 9).
- A 5- or 6-digit value is a typo or a partial number, never a full number.

## Names and text

- Customer names mix Khmer script (`ចាន់ សុភា`) and romanised Khmer (`Chan Sophea`),
  often in one sheet; the same person can appear both ways.
- Older Windows tools save Latin text as Windows-1252; Khmer text needs UTF-8.
- Province names have several spellings: `Phnom Penh`/`PP`, `Siem Reap`/`Siemreap`,
  `Battambang`/`Battam Bang`, `Kampong Cham`/`Kg Cham`.
