# Cultural Name Patterns — Entity Resolution Reference

## Table of Contents

- [CJK Names](#cjk-names)
- [Arabic Names](#arabic-names)
- [Hispanic Names](#hispanic-names)
- [Patronymic Systems](#patronymic-systems)
- [Korean Romanization](#korean-romanization)
- [Legal Entity Suffixes](#legal-entity-suffixes)

---

## CJK Names

### Rules

Apply family-name-first convention. In Chinese, Japanese, and Korean contexts the family name precedes the given name. For `方秀宝`: family = 方, given = 秀宝.

Normalize all romanized forms to pinyin before comparison. Compare family name and given name separately — never concatenate into a single string.

Handle reversed order in Western contexts. Many CJK individuals swap to given-first order when writing in English. Treat both orderings as valid candidates.

Map simplified and traditional characters to the same canonical form:

| Simplified | Traditional | Pinyin |
|-----------|-------------|--------|
| 张 | 張 | Zhāng |
| 刘 | 劉 | Liú |
| 陈 | 陳 | Chén |
| 赵 | 趙 | Zhào |
| 黄 | 黃 | Huáng |

#### Romanization Systems

| Characters | Pinyin | Wade-Giles | Jyutping (Cantonese) |
|-----------|--------|------------|----------------------|
| 方 | Fāng | Fang | Fong1 |
| 秀宝 | Xiùbǎo | Hsiu-Pao | Sau3-bou2 |
| 张伟 | Zhāng Wěi | Chang Wei | Zoeng1 Wai5 |
| 李明 | Lǐ Míng | Li Ming | Lei5 Ming4 |

#### Top 10 Chinese Surnames

| Rank | Character | Pinyin | Common English |
|------|----------|--------|----------------|
| 1 | 王 | Wáng | Wang |
| 2 | 李 | Lǐ | Li, Lee |
| 3 | 张/張 | Zhāng | Zhang, Chang |
| 4 | 刘/劉 | Liú | Liu, Lau |
| 5 | 陈/陳 | Chén | Chen, Chan |
| 6 | 杨/楊 | Yáng | Yang |
| 7 | 黄/黃 | Huáng | Huang, Wong |
| 8 | 赵/趙 | Zhào | Zhao, Chao |
| 9 | 周 | Zhōu | Zhou, Chou, Chow |
| 10 | 吴/吳 | Wú | Wu, Ng |

### Pitfalls

- "Wang" is ambiguous: 王 (Wáng) and 汪 (Wāng) are distinct surnames.
- Single-character given names are common (e.g., 李明 = Lǐ Míng). Do not assume given names are always two characters.
- Cantonese romanizations differ drastically from Mandarin pinyin (黄 = Huang in Mandarin, Wong in Cantonese).
- Spacing varies: "Xiubao" vs "Xiu Bao" vs "Xiu-Bao" — strip hyphens and spaces before comparison.

### Examples

| Record A | Record B | Match? | Reason |
|---------|---------|--------|--------|
| 方秀宝 | Xiubao Fang | YES | Pinyin of 方秀宝, Western name order |
| Zhang Wei | Chang Wei | YES | Pinyin vs Wade-Giles for 张伟 |
| 张伟 | 張偉 | YES | Simplified vs Traditional |
| Wang Li | 汪丽 | MAYBE | "Wang" could be 王 or 汪 — require additional context |
| 黄明 | Wong Ming | YES | Mandarin vs Cantonese romanization |

---

## Arabic Names

### Rules

Normalize all Mohammed variants to a single canonical form before comparison. Strip the definite article (al-/el-/ul-/Al-/El-) and treat all forms as equivalent. Compare on first name + immediate patronym (father's name).

#### Mohammed Variant Table

Treat all of the following as equivalent:

| Spelling | Spelling | Spelling | Spelling |
|----------|----------|----------|----------|
| Muhammad | Mohammed | Mohamed | Mohammad |
| Muhammed | Mohamad | Muhamad | Mohamet |
| Muhamed | Mohamud | Mohd | Muhammet |
| Mehmet | Mahomet | Mamadou | Muhammadu |
| Mahamed | Mukhammad | Mohmed | Mohmad |
| Muhamet | Mahammad | Muhammod | Mohammud |

#### Name Components

| Component | Meaning | Usage |
|-----------|---------|-------|
| Abd / Abdul / Abdel | Servant of | Prefix to divine attribute: Abdul Rahman = Servant of the Merciful |
| Abu | Father of | Kunya (teknonym): Abu Ahmad = Father of Ahmad |
| ibn / bin / ben | Son of | Patronymic link: Ahmad ibn Ali = Ahmad son of Ali |
| bint | Daughter of | Female patronymic: Fatima bint Ali |
| al- / el- / ul- | The (definite article) | Prefix to family/tribal name: al-Rashidi |

#### Transliteration Ambiguities

| Arabic Letter | Possible Romanizations |
|--------------|----------------------|
| ع (ayn) | ', a, nothing |
| ح (ha) | H, h, 7 |
| خ (kha) | Kh, 5 |
| ق (qaf) | Q, K, G |
| غ (ghayn) | Gh, g |
| ث (tha) | Th, S |
| ذ (dhal) | Dh, Z, Th |

#### Matching Strategy

1. Strip articles: al-, el-, ul-, Al-, El-, Ul-.
2. Normalize Mohammed variants to canonical "Muhammad".
3. Normalize Abdul/Abdel/Abd to "Abd".
4. Extract first name + immediate patronym (ibn/bin X).
5. Compare these two tokens with fuzzy matching.

### Pitfalls

- The same person may appear with 2 tokens ("Mohamed Ali") or 6 tokens ("Muhammad ibn Ahmad ibn Ali al-Rashidi al-Qurashi"). Match on the first name + immediate patronym.
- "Abdul" is not a standalone name — it is always "Abdul X" (e.g., Abdul Rahman). Do not split Abdul from its complement.
- "Abu" names are teknonyms, not birth names. "Abu Ahmad" and "Muhammad" could be the same person.
- Country-specific conventions: North African names often use French transliteration (Mohamed instead of Muhammad).

### Examples

| Record A | Record B | Match? | Reason |
|---------|---------|--------|--------|
| Muhammad al-Rashidi | Mohamed El Rashidi | YES | Mohammed variant + article variant |
| Ahmad bin Abdullah | Ahmed Abdullah | YES | Patronymic "bin" dropped, Ahmad/Ahmed equivalent |
| Abdul Rahman al-Saud | Abdel Rahman Al Saud | YES | Abdul/Abdel equivalent, article variant |
| Muhammad Ali | Muhammad ibn Ali al-Hashimi | YES | Same first + patronym, extended chain in B |
| Abu Ahmad | Ahmad al-Masri | NO | Abu Ahmad is a teknonym, not name "Ahmad" |

---

## Hispanic Names

### Rules

Recognize dual surname structure: primer apellido (father's surname) + segundo apellido (mother's surname). Match on EITHER surname individually — "García" alone should match "García López".

Strip connectors ("de", "del", "de la", "de los", "de las") before surname comparison. Treat compound first names as a single unit.

#### Dual Surname Structure

```
María del Carmen García López
|_________________| |____| |____|
    First name      Father  Mother
                    surname surname
```

In Spain, both surnames are used formally. In many Latin American countries, the mother's surname is dropped in informal records. In some countries (e.g., Portugal, Brazil), the order is reversed: mother's surname first.

#### Compound First Names

Treat these as a single first name — do not split:

| Compound Name | NOT |
|--------------|-----|
| María del Carmen | First: María, Middle: del Carmen |
| Juan Carlos | First: Juan, Middle: Carlos |
| María José | First: María, Middle: José |
| José Luis | First: José, Middle: Luis |
| Ana María | First: Ana, Middle: María |

#### Connectors

Strip these before surname comparison: de, del, de la, de los, de las, y.

"Luis de la Cruz" → surname = "Cruz".
"Carlos García y López" → surnames = "García", "López".

### Pitfalls

- Do not treat "de la Cruz" as three separate surname tokens. "de la" is a connector; "Cruz" is the surname.
- A woman may use her husband's surname with "de": "María García de Rodríguez" = born García, married to Rodríguez.
- "y" between surnames is a connector (Spain): "García y López" = two surnames, not three tokens.
- Portuguese/Brazilian order reverses the surname sequence and may include multiple maternal surnames.

### Examples

| Record A | Record B | Match? | Reason |
|---------|---------|--------|--------|
| María García López | María García | YES | Mother's surname dropped |
| Juan Carlos Rodríguez Pérez | J.C. Rodríguez | YES | Compound first name abbreviated, mother's surname dropped |
| Luis de la Cruz | Luis Cruz | YES | Connector "de la" stripped |
| Ana María López de García | Ana María López | YES | Married name "de García" dropped |
| Carlos García y López | Carlos García López | YES | Connector "y" stripped |

---

## Patronymic Systems

### Malay / Indonesian

#### Rules

"bin" (son of) and "binti" (daughter of) link a person to their father. These are not surnames. Match on given name + father's name.

```
Ahmad bin Abdullah
|___| |_| |______|
Given  of  Father's name
```

Strip "bin" and "binti" before comparison. The father's name functions like a surname for matching but is not hereditary.

#### Pitfalls

- "bin"/"binti" names have no family surname. Do not search for one.
- In Malaysian identity documents, the full patronymic chain appears. In informal records, only the given name may be present.

#### Examples

| Record A | Record B | Match? | Reason |
|---------|---------|--------|--------|
| Ahmad bin Abdullah | Ahmad Abdullah | YES | "bin" stripped |
| Siti binti Ibrahim | Siti Ibrahim | YES | "binti" stripped |
| Ahmad bin Abdullah | Ahmad bin Ibrahim | NO | Different fathers |

### Icelandic

#### Rules

Icelandic names use patronymics (occasionally matronymics) with -son (son) or -dóttir (daughter). These are NOT surnames. Match on given name primarily; use patronymic to disambiguate.

```
Björk Guðmundsdóttir
|___| |______________|
Given  Father Guðmund + dóttir
```

#### Pitfalls

- Siblings have the same patronymic but parents do not share it with children.
- Icelanders are listed by given name in directories, not by patronymic.
- Some Icelanders have adopted family surnames (rare, mostly legacy).

#### Examples

| Record A | Record B | Match? | Reason |
|---------|---------|--------|--------|
| Björk Guðmundsdóttir | Björk Gudmundsdottir | YES | Accent normalization |
| Jón Sigurðsson | Jon Sigurdsson | YES | Accent normalization |

### Slavic

#### Rules

Slavic patronymic/surname suffixes encode gender. Normalize by stripping gender suffixes before comparison.

| Male | Female | Root |
|------|--------|------|
| Ivanov | Ivanova | Ivan- |
| Petrov | Petrova | Petr- |
| Sidorov | Sidorova | Sidor- |
| Sergeevich | Sergeevna | Serge- (patronymic) |

Russian full names have three parts: given name + patronymic + surname. "Ivan Sergeevich Petrov" = Ivan, son of Sergei, family Petrov.

#### Matching Strategy

1. Strip gender suffixes: -ov/-ova, -ev/-eva, -in/-ina, -sky/-skaya.
2. Compare the root form.
3. For Russian names, match on given name + surname; patronymic is supplementary.

#### Pitfalls

- The patronymic (middle name) looks like a surname but is not. "Sergeevich" means "son of Sergei."
- Polish surnames use -ski/-ska: "Kowalski"/"Kowalska" — normalize to "Kowalsk-".
- Czech surnames use -ová for women: "Novák"/"Nováková" — normalize to "Novák-".

#### Examples

| Record A | Record B | Match? | Reason |
|---------|---------|--------|--------|
| Ivan Petrov | Irina Petrova | NO | Different given names, same family |
| Anna Kowalska | Anna Kowalski | MAYBE | Gender variant of same surname — verify given name context |
| Dmitri Ivanovich Sokolov | Dmitri Sokolov | YES | Patronymic dropped |

### Cross-Reference

For Arabic patronymics (ibn/bint), see the [Arabic Names](#arabic-names) section.

---

## Korean Romanization

### Rules

Normalize Korean surnames to a canonical Hangul form before comparison. Accept all common romanization variants as equivalent. Fuzzy-match given names due to high romanization variability.

#### Surname Mapping Table

| Hangul | Revised | McCune-Reischauer | Common English Variants |
|--------|---------|-------------------|------------------------|
| 김 | Gim | Kim | Kim, Gim |
| 이 | I | Yi | Lee, Yi, Rhee, Li, Ri |
| 박 | Bak | Pak | Park, Pak, Bak |
| 정 | Jeong | Chŏng | Jung, Jeong, Chung, Chong, Cheong |
| 최 | Choe | Ch'oe | Choi, Choe, Chwe |
| 조 | Jo | Cho | Jo, Cho, Joe |
| 강 | Gang | Kang | Kang, Gang, Kahng |
| 윤 | Yun | Yun | Yoon, Yun, Yune |
| 장 | Jang | Chang | Jang, Chang, Jahng |
| 한 | Han | Han | Han, Hahn |

#### Given Name Romanization

Given name romanization varies widely. The same name 민준 can appear as:

| Variant | System/Style |
|---------|-------------|
| Minjun | Revised, no space |
| Min-jun | Revised, hyphenated |
| Min Jun | Revised, spaced |
| Minjoon | Informal variant |
| Min-Joon | Informal, hyphenated |

#### Matching Strategy

1. Map surname to canonical Hangul using the table above.
2. Normalize given name: strip hyphens, collapse spaces, lowercase.
3. Apply fuzzy matching on given name (Levenshtein distance or phonetic similarity).
4. Accept match if surname maps to same Hangul AND given name similarity > 0.7.

### Pitfalls

- Korean names have many equally valid romanizations. Do not reject a match because of romanization differences alone.
- "Lee" is the most common English rendering of 이 but is also a common English/Chinese surname — require context.
- Some Korean given names are single syllable (e.g., 준 = Jun/Joon). Do not assume two-syllable given names.
- Generational names (돌림자) mean siblings share one syllable — do not conflate siblings.

### Examples

| Record A | Record B | Match? | Reason |
|---------|---------|--------|--------|
| Kim Min-jun | Gim Minjoon | YES | Kim/Gim same surname, Min-jun/Minjoon same given |
| Park Jiyoung | Bak Ji-Young | YES | Park/Bak = 박, Jiyoung/Ji-Young equivalent |
| Lee Seung-hyun | Yi Seunghyun | YES | Lee/Yi = 이, spacing difference only |
| Choi Soo-bin | Choe Su-bin | YES | Choi/Choe = 최, Soo/Su equivalent |
| Jung Hae-in | Cheong Haein | YES | Jung/Cheong = 정, spacing difference |

---

## Legal Entity Suffixes

### Rules

Strip all legal entity suffixes before comparing company names. Treat equivalent forms within each jurisdiction as identical.

#### Equivalence Table by Jurisdiction

| Jurisdiction | Suffixes (all equivalent within row) |
|-------------|--------------------------------------|
| **UK** | Ltd, Limited, PLC, Public Limited Company |
| **US** | Inc, Inc., Incorporated, Corp, Corp., Corporation, LLC, L.L.C., LLP |
| **Germany** | GmbH, Gesellschaft mit beschränkter Haftung, AG, Aktiengesellschaft, KG, OHG |
| **Japan** | 株式会社, KK, K.K., Kabushiki Kaisha, Kabushiki Gaisha |
| **Korea** | 주식회사, 유한회사, Co., Ltd. |
| **France** | SA, S.A., Société Anonyme, SARL, S.A.R.L., SAS, S.A.S. |
| **Spain** | SL, S.L., Sociedad Limitada, SA, S.A., Sociedad Anónima |
| **Netherlands** | BV, B.V., NV, N.V., Besloten Vennootschap, Naamloze Vennootschap |
| **Australia** | Pty Ltd, Pty. Ltd., Proprietary Limited |
| **Singapore** | Pte Ltd, Pte. Ltd., Private Limited |
| **Italy** | SpA, S.p.A., Srl, S.r.l. |
| **Brazil** | Ltda, S.A., SA |
| **India** | Pvt Ltd, Private Limited, Ltd, Limited |
| **China** | 有限公司, 有限责任公司, Co., Ltd. |

#### Normalization Procedure

1. Uppercase the entity name.
2. Strip periods from suffix tokens (e.g., "Inc." → "Inc").
3. Remove the suffix from the end of the name.
4. Trim trailing whitespace, commas, and hyphens.
5. Compare the remaining core names.

### Pitfalls

- "SA" is ambiguous: it appears in French (Société Anonyme), Spanish (Sociedad Anónima), Brazilian, and other contexts. Do not use suffix alone to infer jurisdiction.
- "Ltd" appears in UK, Indian, Singaporean, and other contexts — it is not jurisdiction-specific.
- Some companies embed the suffix mid-name for branding: "GmbH Solutions" — only strip trailing suffixes.
- Japanese 株式会社 can appear before or after the company name (前株 vs 後株): 株式会社トヨタ vs トヨタ株式会社.
- "Co., Ltd." is used across multiple Asian jurisdictions (Japan, Korea, China, Taiwan).

### Examples

| Record A | Record B | Match? | Reason |
|---------|---------|--------|--------|
| Toyota Motor Corp. | Toyota Motor Corporation | YES | Corp./Corporation equivalent |
| Samsung Electronics Co., Ltd. | 삼성전자 주식회사 | YES | English/Korean equivalent, suffixes stripped |
| Siemens AG | Siemens Aktiengesellschaft | YES | AG = Aktiengesellschaft |
| 株式会社ソニー | Sony KK | YES | 株式会社 = KK, ソニー = Sony |
| Total SA (France) | Total SA (Spain) | MAYBE | Same abbreviation, different jurisdictions — verify context |
