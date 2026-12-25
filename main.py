# ============================================================================
# Библиотеки и настройки на прозореца
# ============================================================================
import asyncio
import math
import platform
import sys
from pathlib import Path

import pygame
from functools import lru_cache

WIDTH, HEIGHT = 1600, 900
WEB_WIDTH, WEB_HEIGHT = 1280, 720
# Pygbag can expose either Emscripten or WASI in the browser.
# Keep touch-sized cells on narrow screens and use viewport pixels on wider ones.
IS_WEB = sys.platform in ("emscripten", "wasi")
FPS = 60
INFO_PANEL_ANIMATION_MS = 130
BACKGROUND = (9, 14, 26)
SURFACE = (17, 26, 43)
SURFACE_ALT = (23, 35, 55)
BORDER = (43, 59, 83)
TEXT = (235, 242, 255)
MUTED = (151, 166, 190)
ACCENT = (91, 180, 255)
HEADER_TITLE_Y = 17
HEADER_SEARCH_Y = 74
HEADER_DIVIDER_Y = 109
HEADER_MARGIN = 28

# Малки локални помощни структури. Те заменят нуждата от допълнителни
# библиотеки за кеширане и изчисления.
SEARCH_CACHE = {}
FORMULA_CACHE = {}
TABLE_STATISTICS_CACHE = None
BACKGROUND_OVERLAY_CACHE = {}
GLOW_SURFACE_CACHE = {}


def get_web_display_size():
    """Use a touch-friendly minimum canvas and expand it to the browser viewport."""
    browser_window = getattr(platform, "window", None)
    if browser_window is None:
        return WEB_WIDTH, WEB_HEIGHT

    width = int(browser_window.innerWidth)
    height = int(browser_window.innerHeight)
    return max(900, width), max(700, height)


def greatest_common_divisor(first, second):
    """Намира най-големия общ делител само с вградени операции."""
    first = abs(first)
    second = abs(second)
    while second:
        first, second = second, first % second
    return first


def cartesian_product(option_groups):
    """Създава декартово произведение без itertools.product."""
    combinations = [()]
    for options in option_groups:
        next_combinations = []
        for prefix in combinations:
            for option in options:
                next_combinations.append(prefix + (option,))
        combinations = next_combinations
    return combinations


def pulse_wave(value, period):
    """Връща плавна синусоидална вълна между 0 и 1."""
    if period <= 0:
        return 0.0
    position = value % period
    return 0.5 - 0.5 * math.cos(math.tau * position / period)

# ============================================================================
# Категории и цветове
# ============================================================================
# Тук е записан цветът на всяка категория елементи.
CATEGORY_COLORS = {
    "alkali metal": (91, 145, 255),
    "alkaline earth metal": (63, 205, 164),
    "transition metal": (55, 190, 220),
    "other metal": (177, 119, 255),
    "other non-metal": (220, 190, 83),
    "halogen": (231, 112, 190),
    "inert gas": (115, 205, 125),
    "lanthanide": (235, 164, 75),
    "actinide": (220, 116, 91),
}
RADIOACTIVE_ELEMENTS = {43, 61, *range(83, 119)}
# Тук са българските имена на категориите.
CATEGORY_LABELS_BG = {
    "alkali metal": "Алкални метали",
    "alkaline earth metal": "Алкалоземни метали",
    "transition metal": "Преходни метали",
    "other metal": "Други метали",
    "other non-metal": "Други неметали",
    "halogen": "Халогени",
    "inert gas": "Инертни газове",
    "lanthanide": "Лантаноиди",
    "actinide": "Актиноиди",
}

# ============================================================================
# Имена и данни за елементите
# ============================================================================
# Номерът на елемента сочи към името му на латиница.
ELEMENT_NAMES_LATIN = {
    1: "Hydrogen",
    2: "Helium",
    3: "Lithium",
    4: "Beryllium",
    5: "Boron",
    6: "Carbon",
    7: "Nitrogen",
    8: "Oxygen",
    9: "Fluorine",
    10: "Neon",
    11: "Sodium",
    12: "Magnesium",
    13: "Aluminium",
    14: "Silicon",
    15: "Phosphorus",
    16: "Sulfur",
    17: "Chlorine",
    18: "Argon",
    19: "Potassium",
    20: "Calcium",
    21: "Scandium",
    22: "Titanium",
    23: "Vanadium",
    24: "Chromium",
    25: "Manganese",
    26: "Iron",
    27: "Cobalt",
    28: "Nickel",
    29: "Copper",
    30: "Zinc",
    31: "Gallium",
    32: "Germanium",
    33: "Arsenic",
    34: "Selenium",
    35: "Bromine",
    36: "Krypton",
    37: "Rubidium",
    38: "Strontium",
    39: "Yttrium",
    40: "Zirconium",
    41: "Niobium",
    42: "Molybdenum",
    43: "Technetium",
    44: "Ruthenium",
    45: "Rhodium",
    46: "Palladium",
    47: "Silver",
    48: "Cadmium",
    49: "Indium",
    50: "Tin",
    51: "Antimony",
    52: "Tellurium",
    53: "Iodine",
    54: "Xenon",
    55: "Caesium",
    56: "Barium",
    57: "Lanthanum",
    58: "Cerium",
    59: "Praseodymium",
    60: "Neodymium",
    61: "Promethium",
    62: "Samarium",
    63: "Europium",
    64: "Gadolinium",
    65: "Terbium",
    66: "Dysprosium",
    67: "Holmium",
    68: "Erbium",
    69: "Thulium",
    70: "Ytterbium",
    71: "Lutetium",
    72: "Hafnium",
    73: "Tantalum",
    74: "Tungsten",
    75: "Rhenium",
    76: "Osmium",
    77: "Iridium",
    78: "Platinum",
    79: "Gold",
    80: "Mercury",
    81: "Thallium",
    82: "Lead",
    83: "Bismuth",
    84: "Polonium",
    85: "Astatine",
    86: "Radon",
    87: "Francium",
    88: "Radium",
    89: "Actinium",
    90: "Thorium",
    91: "Protactinium",
    92: "Uranium",
    93: "Neptunium",
    94: "Plutonium",
    95: "Americium",
    96: "Curium",
    97: "Berkelium",
    98: "Californium",
    99: "Einsteinium",
    100: "Fermium",
    101: "Mendelevium",
    102: "Nobelium",
    103: "Lawrencium",
    104: "Rutherfordium",
    105: "Dubnium",
    106: "Seaborgium",
    107: "Bohrium",
    108: "Hassium",
    109: "Meitnerium",
    110: "Darmstadtium",
    111: "Roentgenium",
    112: "Copernicium",
    113: "Nihonium",
    114: "Flerovium",
    115: "Moscovium",
    116: "Livermorium",
    117: "Tennessine",
    118: "Oganesson",
}
# Всеки елемент е записан като кортеж с тези данни в този ред:
# (номер, символ, българско име, категория, атомна маса).
# Например: (1, "H", "Водород", "other non-metal", 1.008)
ELEMENT_DATA = [
    (1, "H", "Водород", "other non-metal", 1.008),
    (2, "He", "Хелий", "inert gas", 4.0026),
    (3, "Li", "Литий", "alkali metal", 6.94),
    (4, "Be", "Берилий", "alkaline earth metal", 9.0122),
    (5, "B", "Бор", "other non-metal", 10.81),
    (6, "C", "Въглерод", "other non-metal", 12.011),
    (7, "N", "Азот", "other non-metal", 14.007),
    (8, "O", "Кислород", "other non-metal", 15.999),
    (9, "F", "Флуор", "halogen", 18.998),
    (10, "Ne", "Неон", "inert gas", 20.180),
    (11, "Na", "Натрий", "alkali metal", 22.990),
    (12, "Mg", "Магнезий", "alkaline earth metal", 24.305),
    (13, "Al", "Алуминий", "other metal", 26.982),
    (14, "Si", "Силиций", "other non-metal", 28.085),
    (15, "P", "Фосфор", "other non-metal", 30.974),
    (16, "S", "Сяра", "other non-metal", 32.065),
    (17, "Cl", "Хлор", "halogen", 35.45),
    (18, "Ar", "Аргон", "inert gas", 39.948),
    (19, "K", "Калий", "alkali metal", 39.098),
    (20, "Ca", "Калций", "alkaline earth metal", 40.078),
    (21, "Sc", "Скандий", "transition metal", 44.955907),
    (22, "Ti", "Титан", "transition metal", 47.867),
    (23, "V", "Ванадий", "transition metal", 50.942),
    (24, "Cr", "Хром", "transition metal", 51.996),
    (25, "Mn", "Манган", "transition metal", 54.938),
    (26, "Fe", "Желязо", "transition metal", 55.845),
    (27, "Co", "Кобалт", "transition metal", 58.933),
    (28, "Ni", "Никел", "transition metal", 58.693),
    (29, "Cu", "Мед", "transition metal", 63.546),
    (30, "Zn", "Цинк", "transition metal", 65.38),
    (31, "Ga", "Галий", "other metal", 69.723),
    (32, "Ge", "Германий", "other metal", 72.630),
    (33, "As", "Арсен", "other non-metal", 74.921),
    (34, "Se", "Селен", "other non-metal", 78.971),
    (35, "Br", "Бром", "halogen", 79.904),
    (36, "Kr", "Криптон", "inert gas", 83.798),
    (37, "Rb", "Рубидий", "alkali metal", 85.468),
    (38, "Sr", "Стронций", "alkaline earth metal", 87.62),
    (39, "Y", "Итрий", "transition metal", 88.906),
    (40, "Zr", "Цирконий", "transition metal", 91.224),
    (41, "Nb", "Ниобий", "transition metal", 92.90637),
    (42, "Mo", "Молибден", "transition metal", 95.95),
    (43, "Tc", "Технеций", "transition metal", 98),
    (44, "Ru", "Рутений", "transition metal", 101.07),
    (45, "Rh", "Родий", "transition metal", 102.91),
    (46, "Pd", "Паладий", "transition metal", 106.42),
    (47, "Ag", "Сребро", "transition metal", 107.87),
    (48, "Cd", "Кадмий", "transition metal", 112.41),
    (49, "In", "Индий", "other metal", 114.82),
    (50, "Sn", "Калай", "other metal", 118.71),
    (51, "Sb", "Антимон", "other metal", 121.76),
    (52, "Te", "Телур", "other non-metal", 127.60),
    (53, "I", "Йод", "halogen", 126.90),
    (54, "Xe", "Ксенон", "inert gas", 131.29),
    (55, "Cs", "Цезий", "alkali metal", 132.91),
    (56, "Ba", "Барий", "alkaline earth metal", 137.33),
    (57, "La", "Лантан", "lanthanide", 138.91),
    (58, "Ce", "Церий", "lanthanide", 140.12),
    (59, "Pr", "Празеодим", "lanthanide", 140.91),
    (60, "Nd", "Неодим", "lanthanide", 144.24),
    (61, "Pm", "Прометий", "lanthanide", 145),
    (62, "Sm", "Самарий", "lanthanide", 150.36),
    (63, "Eu", "Европий", "lanthanide", 151.97),
    (64, "Gd", "Гадолиний", "lanthanide", 157.25),
    (65, "Tb", "Тербий", "lanthanide", 158.93),
    (66, "Dy", "Диспрозий", "lanthanide", 162.50),
    (67, "Ho", "Холмий", "lanthanide", 164.93),
    (68, "Er", "Ербий", "lanthanide", 167.26),
    (69, "Tm", "Тулий", "lanthanide", 168.93),
    (70, "Yb", "Итербий", "lanthanide", 173.05),
    (71, "Lu", "Лутеций", "lanthanide", 174.97),
    (72, "Hf", "Хафний", "transition metal", 178.49),
    (73, "Ta", "Тантал", "transition metal", 180.95),
    (74, "W", "Волфрам", "transition metal", 183.84),
    (75, "Re", "Рений", "transition metal", 186.21),
    (76, "Os", "Осмий", "transition metal", 190.23),
    (77, "Ir", "Иридий", "transition metal", 192.22),
    (78, "Pt", "Платина", "transition metal", 195.08),
    (79, "Au", "Злато", "transition metal", 196.97),
    (80, "Hg", "Живак", "transition metal", 200.59),
    (81, "Tl", "Талий", "other metal", 204.38),
    (82, "Pb", "Олово", "other metal", 207.2),
    (83, "Bi", "Бисмут", "other metal", 208.98),
    (84, "Po", "Полоний", "other metal", 209),
    (85, "At", "Астатий", "halogen", 210),
    (86, "Rn", "Радон", "inert gas", 222),
    (87, "Fr", "Франций", "alkali metal", 223),
    (88, "Ra", "Радий", "alkaline earth metal", 226),
    (89, "Ac", "Актиний", "actinide", 227),
    (90, "Th", "Торий", "actinide", 232.04),
    (91, "Pa", "Протактиний", "actinide", 231.04),
    (92, "U", "Уран", "actinide", 238.03),
    (93, "Np", "Нептуний", "actinide", 237),
    (94, "Pu", "Плутоний", "actinide", 244),
    (95, "Am", "Америций", "actinide", 243),
    (96, "Cm", "Кюрий", "actinide", 247),
    (97, "Bk", "Берклий", "actinide", 247),
    (98, "Cf", "Калифорний", "actinide", 251),
    (99, "Es", "Айнщайний", "actinide", 252),
    (100, "Fm", "Фермий", "actinide", 257),
    (101, "Md", "Менделевий", "actinide", 258),
    (102, "No", "Нобелий", "actinide", 259),
    (103, "Lr", "Лоуренсий", "actinide", 266),
    (104, "Rf", "Ръдърфордий", "transition metal", 267),
    (105, "Db", "Дубний", "transition metal", 268),
    (106, "Sg", "Сиборгий", "transition metal", 269),
    (107, "Bh", "Борий", "transition metal", 270),
    (108, "Hs", "Хасий", "transition metal", 270),
    (109, "Mt", "Майтнерий", "transition metal", 270),
    (110, "Ds", "Дармщатий", "transition metal", 270),
    (111, "Rg", "Рьонтгений", "transition metal", 270),
    (112, "Cn", "Коперниций", "transition metal", 270),
    (113, "Nh", "Нихоний", "other metal", 284),
    (114, "Fl", "Фльоровий", "other metal", 289),
    (115, "Mc", "Московий", "other metal", 290),
    (116, "Lv", "Ливърморий", "other metal", 293),
    (117, "Ts", "Тенесин", "halogen", 294),
    (118, "Og", "Оганесон", "inert gas", 294),
]

# ============================================================================
# Физични свойства и поправки на масите
# ============================================================================
# За всеки номер е записано кратко описание на елемента.
PHYSICAL_PROPERTIES_BG = {
    1: "Безцветен двуатомен газ; най-лекият химичен елемент.",
    2: "Безцветен, химически инертен газ; вторият най-лек елемент.",
    3: "Мек, сребристобял твърд метал; реагира с вода.",
    4: "Твърд, стоманеносив метал.",
    5: "Твърд металоид; аморфният бор е кафяв, а кристалният е тъмен.",
    6: "Твърдо неметално вещество с форми като графит и диамант.",
    7: "Безцветен двуатомен газ.",
    8: "Безцветен двуатомен газ.",
    9: "Бледожълт, силно реактивен газ.",
    10: "Безцветен инертен газ; свети оранжево-червено при електричен разряд.",
    11: "Мек, сребрист твърд метал; реагира бурно с вода.",
    12: "Сребристобял лек метал; гори с ярка бяла светлина.",
    13: "Лек, сребристобял твърд метал.",
    14: "Твърд, крехък сив металоид и полупроводник.",
    15: "Твърдо неметално вещество с бели, червени и черни форми.",
    16: "Жълто, крехко твърдо неметално вещество.",
    17: "Жълто-зелен, задушлив газ.",
    18: "Безцветен, химически инертен газ.",
    19: "Мек, сребрист твърд метал; реагира бурно с вода.",
    20: "Сребристобял твърд метал.",
    21: "Сребристобял лек твърд метал.",
    22: "Сребристосив, здрав твърд метал.",
    23: "Твърд, сребристосив метал.",
    24: "Лъскав, твърд сребристосив метал.",
    25: "Твърд, чуплив сребристосив метал.",
    26: "Сребристосив твърд метал.",
    27: "Твърд, сребрист метал със синкав оттенък.",
    28: "Твърд, сребристобял метал.",
    29: "Червеникав, ковък твърд метал.",
    30: "Синкаво-бял твърд метал.",
    31: "Мек, сребрист метал; топи се близо до стайна температура.",
    32: "Сив, крехък металоид.",
    33: "Сив, крехък металоид.",
    34: "Твърдо неметално вещество с червени, сиви и черни форми.",
    35: "Червено-кафява летлива течност; образува червеникави пари.",
    36: "Безцветен, химически инертен газ.",
    37: "Мек, сребрист твърд метал при стайна температура.",
    38: "Сребрист твърд метал; на въздух бързо потъмнява.",
    39: "Сребристобял твърд метал.",
    40: "Сребристосив, устойчив на корозия твърд метал.",
    41: "Сребристосив, пластичен твърд метал.",
    42: "Твърд, сребристосив метал с висока температура на топене.",
    43: "Радиоактивен сребристосив метал.",
    44: "Твърд, сребристобял метал.",
    45: "Твърд, сребристобял метал.",
    46: "Сребристобял твърд метал.",
    47: "Лъскав, сребристобял метал; потъмнява при контакт със серни съединения.",
    48: "Мек, сребристобял твърд метал.",
    49: "Мек, сребрист твърд метал.",
    50: "Сребристобял твърд метал.",
    51: "Лъскав, сребрист, но крехък металоид.",
    52: "Сребристосив, крехък металоид.",
    53: "Тъмносиво твърдо вещество; при нагряване образува виолетови пари.",
    54: "Безцветен, химически инертен газ.",
    55: "Мек, златистосребрист твърд метал при стайна температура.",
    56: "Сребристобял твърд метал.",
    57: "Сребристобял, реактивен твърд метал.",
    58: "Сребрист метал; бързо се окислява на въздух.",
    59: "Сребрист твърд метал.",
    60: "Сребрист твърд метал.",
    61: "Радиоактивен метал; физичните му свойства са изследвани ограничено.",
    62: "Сребристобял твърд метал.",
    63: "Мек, сребристобял твърд метал.",
    64: "Сребристобял твърд метал.",
    65: "Сребристобял твърд метал.",
    66: "Сребристобял твърд метал.",
    67: "Сребристобял твърд метал.",
    68: "Сребристобял твърд метал.",
    69: "Сребрист твърд метал.",
    70: "Мек, сребрист твърд метал.",
    71: "Сребристобял твърд метал; най-тежкият от лантаноидите.",
    72: "Сребристосив, твърд метал; устойчив на корозия.",
    73: "Твърд, плътен синкавосив метал.",
    74: "Твърд, сивобял метал с изключително висока температура на топене.",
    75: "Твърд, плътен сребристосив метал.",
    76: "Твърд, синкавобял и изключително плътен метал.",
    77: "Много твърд, плътен сребристобял метал.",
    78: "Плътен, сребристобял твърд метал.",
    79: "Жълт, ковък твърд метал.",
    80: "Сребриста течност при стайна температура.",
    81: "Мек, сребристобял метал със синкав оттенък.",
    82: "Мек, плътен метал със синкавосив цвят.",
    83: "Сребристобял, крехък метал с розов оттенък.",
    84: "Радиоактивен сребристосив твърд метал.",
    85: "Радиоактивен халоген; макроскопичните му свойства не са измерени надеждно.",
    86: "Безцветен, радиоактивен благороден газ.",
    87: "Силно радиоактивен алкален елемент; макроскопичните му свойства не са измерени.",
    88: "Радиоактивен сребристобял твърд метал.",
    89: "Радиоактивен сребрист твърд метал.",
    90: "Радиоактивен, сребристобял твърд метал.",
    91: "Радиоактивен, плътен сребристосив метал.",
    92: "Радиоактивен, плътен сребристосив метал.",
    93: "Радиоактивен сребрист метал; потъмнява на въздух.",
    94: "Радиоактивен сребрист метал; потъмнява на въздух.",
    95: "Радиоактивен метал; макроскопичните му свойства са изследвани ограничено.",
    96: "Радиоактивен метал; макроскопичните му свойства са изследвани ограничено.",
    97: "Радиоактивен метал; макроскопичните му свойства са изследвани ограничено.",
    98: "Радиоактивен метал; макроскопичните му свойства са изследвани ограничено.",
    99: "Синтетичен радиоактивен елемент; физичните му свойства са известни ограничено.",
    100: "Синтетичен радиоактивен елемент; макроскопичните му свойства не са установени.",
    101: "Синтетичен радиоактивен елемент; макроскопичните му свойства не са установени.",
    102: "Синтетичен радиоактивен елемент; макроскопичните му свойства не са установени.",
    103: "Синтетичен радиоактивен елемент; макроскопичните му свойства не са установени.",
    104: "Синтетичен радиоактивен елемент; макроскопичните физични свойства не са установени.",
    105: "Синтетичен радиоактивен елемент; макроскопичните физични свойства не са установени.",
    106: "Синтетичен радиоактивен елемент; макроскопичните физични свойства не са установени.",
    107: "Синтетичен радиоактивен елемент; макроскопичните физични свойства не са установени.",
    108: "Синтетичен радиоактивен елемент; макроскопичните физични свойства не са установени.",
    109: "Синтетичен радиоактивен елемент; макроскопичните физични свойства не са установени.",
    110: "Синтетичен радиоактивен елемент; макроскопичните физични свойства не са установени.",
    111: "Синтетичен радиоактивен елемент; макроскопичните физични свойства не са установени.",
    112: "Синтетичен радиоактивен елемент; макроскопичните физични свойства не са установени.",
    113: "Синтетичен радиоактивен елемент; макроскопичните физични свойства не са установени.",
    114: "Синтетичен радиоактивен елемент; макроскопичните физични свойства не са установени.",
    115: "Синтетичен радиоактивен елемент; макроскопичните физични свойства не са установени.",
    116: "Синтетичен радиоактивен елемент; макроскопичните физични свойства не са установени.",
    117: "Синтетичен радиоактивен елемент; макроскопичните физични свойства не са установени.",
    118: "Синтетичен радиоактивен елемент; макроскопичните физични свойства не са установени.",
}

ATOMIC_MASS_OVERRIDES = {
    16: 32.06,
    18: 39.95,
    21: 44.955907,
    40: 91.222,
    41: 92.90637,
    43: 97,
    33: 74.921595,
    103: 262,
    108: 269,
    109: 277,
    110: 281,
    111: 282,
    112: 285,
    113: 286,
    114: 290,
}

ELEMENTS = [
    (
        number,
        symbol,
        name,
        category,
        ATOMIC_MASS_OVERRIDES.get(number, mass),
        PHYSICAL_PROPERTIES_BG[number],
    )
    for number, symbol, name, category, mass in ELEMENT_DATA
]
BY_SYMBOL = {element[1]: element for element in ELEMENTS}

# ============================================================================
# Място на елементите в периодичната таблица
# ============================================================================
# Всеки ред е период. Поредността в списъка показва колоната (групата).
# None означава празно място.
PERIOD_ROWS = [
    ["H"] + [None] * 16 + ["He"],
    ["Li", "Be"] + [None] * 10 + ["B", "C", "N", "O", "F", "Ne"],
    ["Na", "Mg"] + [None] * 10 + ["Al", "Si", "P", "S", "Cl", "Ar"],
    ["K", "Ca", "Sc", "Ti", "V", "Cr", "Mn", "Fe", "Co", "Ni", "Cu", "Zn", "Ga", "Ge", "As", "Se", "Br", "Kr"],
    ["Rb", "Sr", "Y", "Zr", "Nb", "Mo", "Tc", "Ru", "Rh", "Pd", "Ag", "Cd", "In", "Sn", "Sb", "Te", "I", "Xe"],
    ["Cs", "Ba", None, "Hf", "Ta", "W", "Re", "Os", "Ir", "Pt", "Au", "Hg", "Tl", "Pb", "Bi", "Po", "At", "Rn"],
    ["Fr", "Ra", None, "Rf", "Db", "Sg", "Bh", "Hs", "Mt", "Ds", "Rg", "Cn", "Nh", "Fl", "Mc", "Lv", "Ts", "Og"],
]
VISIBLE_PERIODS = len(PERIOD_ROWS)


FONT_DIRECTORY = Path(__file__).resolve().parent


def load_font(size, bold=False):
    filename = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    path = FONT_DIRECTORY / filename
    return pygame.font.Font(str(path), size)


@lru_cache(maxsize=32)
def get_font_at_size(size, bold=False):
    """Return a cached native-size font variant for hover states."""
    return load_font(size, bold)


# ============================================================================
# Шрифтове, размери и малки помощни функции 
# ============================================================================
def make_fonts(cell_width, cell_height):
    """Прави буквите с подходящ размер за клетките."""
    scale = max(0.65, min(1.5, cell_width / 78, cell_height / 78))
    header_scale = max(0.65, min(1.5, cell_width / 68))
    return {
        "title": load_font(max(18, round(28 * header_scale)), bold=True),
        "subtitle": load_font(max(9, round(13 * header_scale))),
        "symbol": load_font(max(13, round(22 * scale)), bold=True),
        "number": load_font(max(9, round(12 * scale))),
        "name": load_font(max(8, round(11 * scale))),
        "small": load_font(max(9, round(12 * scale))),
        "group": load_font(max(9, round(11 * scale)), bold=True),
        "info_title": load_font(max(22, round(30 * scale)), bold=True),
        "info_symbol": load_font(max(30, round(44 * scale)), bold=True),
        "info_subscript": load_font(max(18, round(24 * scale)), bold=True),
        "info_body": load_font(max(13, round(20 * scale))),
        "info_label": load_font(max(13, round(19 * scale)), bold=True),
        "info_close": load_font(26, bold=True),
        "search": load_font(max(11, round(14 * scale))),
        "panel_heading": load_font(max(12, round(15 * scale)), bold=True),
        "stat_value": load_font(max(17, round(22 * scale)), bold=True),
        "stat_label": load_font(max(9, round(11 * scale))),
        "radioactive": load_font(max(12, round(16 * scale))),
    }

DROPDOWN_OPTIONS = [(None, "Всички категории")] + [
    (category, label) for category, label in CATEGORY_LABELS_BG.items()
] + [
    ("combine", "Комбиниране на елементи"),
    ("statistics", "Статистика на таблицата"),
    ("help", "Помощ и клавиши"),
]

# Примери за добре познати съединения. Изборът на елементи сам по себе си
# не определя химична формула, затова показваме само проверени примери.
KNOWN_COMPOUNDS = [
    (frozenset(("H", "O")), "H₂O", "Вода"),
    (frozenset(("C", "O")), "CO₂", "Въглероден диоксид"),
    (frozenset(("Na", "Cl")), "NaCl", "Натриев хлорид"),
    (frozenset(("N", "H")), "NH₃", "Амоняк"),
    (frozenset(("C", "H")), "CH₄", "Метан"),
    (frozenset(("Mg", "O")), "MgO", "Магнезиев оксид"),
    (frozenset(("Ca", "C", "O")), "CaCO₃", "Калциев карбонат"),
    (frozenset(("H", "Cl")), "HCl", "Хлороводород"),
    (frozenset(("S", "O")), "SO₂", "Серен диоксид"),
    (frozenset(("Fe", "O")), "Fe₂O₃", "Железен(III) оксид"),
]


# ============================================================================
# Помощни функции за търсене и статистика
# ============================================================================
def normalize_search_text(value):
    """Уеднаквява текст за търсене, без да променя оригиналните данни."""
    return " ".join(str(value).casefold().strip().split())


def element_period_and_group(number):
    """Връща периода и групата на елемент по атомния му номер."""
    for period, row in enumerate(PERIOD_ROWS, start=1):
        for group, symbol in enumerate(row, start=1):
            if symbol and BY_SYMBOL[symbol][0] == number:
                return period, group

    if 57 <= number <= 71:
        return 6, number - 54
    if 89 <= number <= 103:
        return 7, number - 86
    return None, None


def element_period_and_block(number):
    """Return an element's period and electron-configuration block."""
    if 57 <= number <= 71:
        return 6, "лантаноид", "f-блок"
    if 89 <= number <= 103:
        return 7, "актиноид", "f-блок"

    for period, row in enumerate(PERIOD_ROWS, start=1):
        for group, symbol in enumerate(row, start=1):
            if symbol and BY_SYMBOL[symbol][0] == number:
                if number == 2 or group <= 2:
                    block = "s-блок"
                elif group <= 12:
                    block = "d-блок"
                else:
                    block = "p-блок"
                return period, group, block

    return None, "—", "—"


def element_search_text(element):
    """Събира всички полета, по които потребителят може да търси."""
    number, symbol, name, category, _, description = element
    period, group = element_period_and_group(number)
    searchable_values = (
        number,
        symbol,
        name,
        ELEMENT_NAMES_LATIN[number],
        category,
        CATEGORY_LABELS_BG.get(category, ""),
        description,
        period,
        group,
    )
    return " ".join(normalize_search_text(value) for value in searchable_values)


def element_matches_query(element, query):
    """Проверява дали елемент съвпада с текст или атомен номер."""
    normalized_query = normalize_search_text(query)
    if not normalized_query:
        return True
    return normalized_query in element_search_text(element)


def find_matching_element_numbers(query):
    """Връща атомните номера на всички съвпадащи елементи."""
    cache_key = normalize_search_text(query)
    if cache_key in SEARCH_CACHE:
        return SEARCH_CACHE[cache_key]

    result = tuple(
        element[0]
        for element in ELEMENTS
        if element_matches_query(element, query)
    )
    if len(SEARCH_CACHE) >= 64:
        SEARCH_CACHE.clear()
    SEARCH_CACHE[cache_key] = result
    return result


def get_elements_for_numbers(numbers):
    """Връща елементите в същия ред, в който са подадени номерата им."""
    return tuple(ELEMENTS[number - 1] for number in numbers)


def calculate_total_mass(elements):
    """Сумира атомните маси на даден набор от елементи."""
    return sum(element[4] for element in elements)


def count_categories(elements):
    """Преброява елементите по категории."""
    counts = {category: 0 for category in CATEGORY_LABELS_BG}
    for element in elements:
        counts[element[3]] = counts.get(element[3], 0) + 1
    return counts


def count_periods(elements):
    """Преброява елементите по периоди."""
    counts = {period: 0 for period in range(1, VISIBLE_PERIODS + 1)}
    for element in elements:
        period, _ = element_period_and_group(element[0])
        if period in counts:
            counts[period] += 1
    return counts


def get_lightest_element(elements):
    """Връща елемента с най-малка атомна маса."""
    return min(elements, key=lambda element: element[4])


def get_heaviest_element(elements):
    """Връща елемента с най-голяма атомна маса."""
    return max(elements, key=lambda element: element[4])


def calculate_table_statistics():
    """Изчислява общите статистики на периодичната таблица."""
    global TABLE_STATISTICS_CACHE
    if TABLE_STATISTICS_CACHE is not None:
        return TABLE_STATISTICS_CACHE

    elements = tuple(ELEMENTS)
    radioactive = tuple(
        element for element in elements if element[0] in RADIOACTIVE_ELEMENTS
    )
    total_mass = calculate_total_mass(elements)
    lightest = get_lightest_element(elements)
    heaviest = get_heaviest_element(elements)
    TABLE_STATISTICS_CACHE = {
        "total": len(elements),
        "radioactive": radioactive,
        "radioactive_count": len(radioactive),
        "category_counts": count_categories(elements),
        "period_counts": count_periods(elements),
        "mass_total": total_mass,
        "mass_average": total_mass / len(elements),
        "lightest": lightest,
        "heaviest": heaviest,
        "mass_range": heaviest[4] - lightest[4],
    }
    return TABLE_STATISTICS_CACHE


def summarize_elements(numbers):
    """Създава кратко обобщение за избрани елементи."""
    elements = get_elements_for_numbers(tuple(sorted(numbers)))
    if not elements:
        return {
            "count": 0,
            "symbols": "",
            "mass": 0.0,
            "categories": {},
        }

    return {
        "count": len(elements),
        "symbols": " + ".join(element[1] for element in elements),
        "mass": calculate_total_mass(elements),
        "categories": count_categories(elements),
    }


def format_mass(mass, decimals=3):
    """Форматира атомна маса с еднакъв брой знаци след десетичната точка."""
    return f"{mass:.{decimals}f} u"


def format_category_count(category, count):
    """Форматира един ред за статистика на категория."""
    label = CATEGORY_LABELS_BG.get(category, category)
    return f"{label}: {count}"


def format_period_count(period, count):
    """Форматира един ред за статистика на период."""
    return f"Период {period}: {count} елемента"


def get_top_categories(category_counts, limit=3):
    """Връща най-многобройните категории."""
    return tuple(
        sorted(
            category_counts.items(),
            key=lambda item: (-item[1], item[0]),
        )[:limit]
    )


def get_top_periods(period_counts, limit=3):
    """Връща периодите с най-много елементи."""
    return tuple(
        sorted(
            period_counts.items(),
            key=lambda item: (-item[1], item[0]),
        )[:limit]
    )


def get_search_result_label(query, result_count):
    """Връща кратък текст за броя резултати от търсене."""
    if not normalize_search_text(query):
        return "Търси по име, символ или номер"
    if result_count == 0:
        return "Няма намерени елементи"
    if result_count == 1:
        return "Намерен е 1 елемент"
    return f"Намерени са {result_count} елемента"

# Най-често срещани степени на окисление за математическо уравновесяване
# на избраните елементи. Подредбата е умишлена: първата стойност се предпочита,
# когато са възможни няколко формули (например Fe(III) преди Fe(II)).
COMMON_OXIDATION_STATES = {
    "H": (1, -1),
    "Li": (1,),
    "Be": (2,),
    "B": (3,),
    "C": (4, -4),
    "N": (-3, 3, 5),
    "O": (-2,),
    "F": (-1,),
    "Na": (1,),
    "Mg": (2,),
    "Al": (3,),
    "Si": (4, -4),
    "P": (-3, 3, 5),
    "S": (-2, 4, 6),
    "Cl": (-1, 1, 3, 5, 7),
    "K": (1,),
    "Ca": (2,),
    "Cr": (3, 6, 2),
    "Mn": (2, 4, 7),
    "Fe": (3, 2),
    "Co": (2, 3),
    "Ni": (2, 3),
    "Cu": (2, 1),
    "Zn": (2,),
    "Ga": (3,),
    "Ge": (4, 2),
    "As": (-3, 3, 5),
    "Se": (-2, 4, 6),
    "Br": (-1, 1, 3, 5, 7),
    "Rb": (1,),
    "Sr": (2,),
    "Ag": (1,),
    "Cd": (2,),
    "In": (3, 1),
    "Sn": (4, 2),
    "Sb": (-3, 3, 5),
    "Te": (-2, 4, 6),
    "I": (-1, 1, 3, 5, 7),
    "Cs": (1,),
    "Ba": (2,),
    "Pt": (2, 4),
    "Au": (3, 1),
    "Hg": (2, 1),
    "Tl": (3, 1),
    "Pb": (4, 2),
    "Bi": (3, 5),
}

PREFERRED_FORMULA_ORDERS = {
    frozenset(("H", "O")): ("H", "O"),
    frozenset(("C", "O")): ("C", "O"),
    frozenset(("Na", "Cl")): ("Na", "Cl"),
    frozenset(("N", "H")): ("N", "H"),
    frozenset(("C", "H")): ("C", "H"),
    frozenset(("Mg", "O")): ("Mg", "O"),
    frozenset(("Ca", "C", "O")): ("Ca", "C", "O"),
    frozenset(("H", "Cl")): ("H", "Cl"),
    frozenset(("S", "O")): ("S", "O"),
    frozenset(("Fe", "O")): ("Fe", "O"),
}

# These are the compounds explicitly presented by the application as known
# examples.  They are kept separate from the generic charge-balancing logic
# because a set of elements can form more than one valid compound.
KNOWN_FORMULA_DETAILS = {
    frozenset(("H", "O")): (("H", "O"), (2, 1), (1, -2)),
    frozenset(("C", "O")): (("C", "O"), (1, 2), (4, -2)),
    frozenset(("Na", "Cl")): (("Na", "Cl"), (1, 1), (1, -1)),
    frozenset(("N", "H")): (("N", "H"), (1, 3), (-3, 1)),
    frozenset(("C", "H")): (("C", "H"), (1, 4), (4, -1)),
    frozenset(("Mg", "O")): (("Mg", "O"), (1, 1), (2, -2)),
    frozenset(("Ca", "C", "O")): (
        ("Ca", "C", "O"),
        (1, 1, 3),
        (2, 4, -2),
    ),
    frozenset(("H", "Cl")): (("H", "Cl"), (1, 1), (1, -1)),
    frozenset(("S", "O")): (("S", "O"), (1, 2), (4, -2)),
    frozenset(("Fe", "O")): (("Fe", "O"), (2, 3), (3, -2)),
}

# Common polyatomic anions.  Charge balancing individual atoms alone cannot
# distinguish, for example, CaO2H2 from Ca(OH)2, so the common group is kept
# together when all of its atoms are selected.
COMMON_POLYATOMIC_ANIONS = (
    (("O", "H"), (1, 1), -1, "hydroxide"),
    (("N", "O"), (1, 2), -1, "nitrite"),
    (("C", "O"), (1, 3), -2, "carbonate"),
    (("S", "O"), (1, 3), -2, "sulfite"),
    (("P", "O"), (1, 4), -3, "phosphate"),
    (("Cl", "O"), (1, 1), -1, "hypochlorite"),
)

POLYATOMIC_ANION_CHARGES = {
    "hydroxide": {"O": -2, "H": 1},
    "nitrite": {"N": 3, "O": -2},
    "carbonate": {"C": 4, "O": -2},
    "sulfite": {"S": 4, "O": -2},
    "phosphate": {"P": 5, "O": -2},
    "hypochlorite": {"Cl": 1, "O": -2},
}


def oxidation_states_for_symbol(symbol):
    """Връща най-често срещаните степени на окисление със знак."""
    if symbol in COMMON_OXIDATION_STATES:
        return COMMON_OXIDATION_STATES[symbol]

    element = BY_SYMBOL.get(symbol)
    if element is None:
        return ()

    category = element[3]
    if category == "alkali metal":
        return (1,)
    if category == "alkaline earth metal":
        return (2,)
    if category == "transition metal":
        return (2,)
    if category == "lanthanide":
        return (3,)
    if category == "actinide":
        return (3, 4, 6)
    if category == "halogen":
        return (-1, 1, 3, 5, 7)
    if category == "other metal":
        return (3,)
    return ()


def minimum_neutral_coefficients(charges):
    """Find the smallest positive integer coefficients with zero charge.

    Starting with one atom of each selected element, a breadth-first search
    adds one atom at a time.  This finds the minimum total number of atoms and
    avoids the arbitrary coefficient limit used by the old implementation.
    """
    if not charges or any(charge == 0 for charge in charges):
        return None
    if not any(charge > 0 for charge in charges):
        return None
    if not any(charge < 0 for charge in charges):
        return None

    initial_coefficients = (1,) * len(charges)
    initial_charge = sum(charges)
    if initial_charge == 0:
        return initial_coefficients

    # A charge reached at an earlier depth can always use the same future
    # steps, so revisiting it cannot produce a smaller solution.
    frontier = {initial_charge: initial_coefficients}
    visited = {initial_charge}

    while frontier:
        next_frontier = {}
        for current_charge, coefficients in frontier.items():
            for index, charge in enumerate(charges):
                new_charge = current_charge + charge
                if new_charge in visited:
                    continue

                new_coefficients = list(coefficients)
                new_coefficients[index] += 1
                new_coefficients = tuple(new_coefficients)
                previous = next_frontier.get(new_charge)
                if previous is None or new_coefficients < previous:
                    next_frontier[new_charge] = new_coefficients

        if 0 in next_frontier:
            return next_frontier[0]

        visited.update(next_frontier)
        frontier = next_frontier

    return None


def format_formula(symbols, coefficients):
    """Форматира символите и изчислените коефициенти като химична формула."""
    return "".join(
        f"{symbol}{coefficient if coefficient > 1 else ''}"
        for symbol, coefficient in zip(symbols, coefficients)
    )


def format_charge_balance(coefficients, charges):
    """Форматира аритметиката, която доказва, че формулата е неутрална."""
    terms = [
        f"{coefficient}x({charge:+d})"
        for coefficient, charge in zip(coefficients, charges)
    ]
    return " + ".join(terms) + " = 0"


def is_metal_symbol(symbol):
    """Return whether a symbol belongs to a metallic element category."""
    element = BY_SYMBOL.get(symbol)
    return element is not None and element[3] in {
        "alkali metal",
        "alkaline earth metal",
        "transition metal",
        "other metal",
        "lanthanide",
        "actinide",
    }


def format_polyatomic_formula(
    cation_symbol,
    cation_coefficient,
    group_symbols,
    group_coefficients,
    group_coefficient,
):
    """Format a formula while keeping a polyatomic ion together."""
    cation = f"{cation_symbol}{cation_coefficient if cation_coefficient > 1 else ''}"
    group = format_formula(group_symbols, group_coefficients)
    if group_coefficient > 1:
        group = f"({group}){group_coefficient}"
    return cation + group


def find_polyatomic_formula(symbols):
    """Return a common cation/polyatomic-anion formula when applicable."""
    selected = frozenset(symbols)
    for group_symbols, group_atom_coefficients, group_charge, group_name in (
        COMMON_POLYATOMIC_ANIONS
    ):
        group_set = frozenset(group_symbols)
        if not group_set.issubset(selected):
            continue

        remaining = selected - group_set
        if len(remaining) != 1:
            continue
        cation_symbol = next(iter(remaining))
        if cation_symbol != "H" and not is_metal_symbol(cation_symbol):
            continue

        cation_charge = next(
            (
                charge
                for charge in oxidation_states_for_symbol(cation_symbol)
                if charge > 0
            ),
            None,
        )
        if cation_charge is None:
            continue

        divisor = greatest_common_divisor(cation_charge, abs(group_charge))
        cation_coefficient = abs(group_charge) // divisor
        group_coefficient = cation_charge // divisor
        atomic_charges = POLYATOMIC_ANION_CHARGES[group_name]
        ordered_symbols = (cation_symbol, *group_symbols)
        coefficients = (
            cation_coefficient,
            *(group_coefficient * coefficient for coefficient in group_atom_coefficients),
        )
        charges = (
            cation_charge,
            *(atomic_charges[symbol] for symbol in group_symbols),
        )
        formula = format_polyatomic_formula(
            cation_symbol,
            cation_coefficient,
            group_symbols,
            group_atom_coefficients,
            group_coefficient,
        )
        return formula, ordered_symbols, coefficients, charges

    return None


def reorder_formula_parts(symbols, coefficients, charges):
    """Use a conventional display order without changing atom counts."""
    preferred_order = PREFERRED_FORMULA_ORDERS.get(frozenset(symbols))
    if preferred_order is not None:
        order = {symbol: index for index, symbol in enumerate(preferred_order)}
        parts = sorted(
            zip(symbols, coefficients, charges),
            key=lambda part: order.get(part[0], len(order)),
        )
    elif any(is_metal_symbol(symbol) for symbol in symbols):
        parts = sorted(
            zip(symbols, coefficients, charges),
            key=lambda part: (
                0 if is_metal_symbol(part[0]) and part[2] > 0 else
                1 if part[2] > 0 else 2,
                symbols.index(part[0]),
            ),
        )
    else:
        # Hill-style ordering is the least surprising fallback for
        # non-metal compounds: carbon, hydrogen, then the remaining atoms.
        parts = sorted(
            zip(symbols, coefficients, charges),
            key=lambda part: (
                0 if part[0] == "C" else 1 if part[0] == "H" else 2,
                symbols.index(part[0]),
            ),
        )

    return tuple(part[0] for part in parts), tuple(
        part[1] for part in parts
    ), tuple(part[2] for part in parts)


def calculate_balanced_formula(symbols):
    """Calculate a neutral formula for two to four distinct elements."""
    symbols = tuple(symbols)
    symbol_set = frozenset(symbols)
    cache_key = (symbol_set, len(symbols))
    if cache_key in FORMULA_CACHE:
        return FORMULA_CACHE[cache_key]

    if not 2 <= len(symbols) <= 4 or len(set(symbols)) != len(symbols):
        FORMULA_CACHE[cache_key] = None
        return None
    if any(symbol not in BY_SYMBOL for symbol in symbols):
        FORMULA_CACHE[cache_key] = None
        return None

    known_formula = KNOWN_FORMULA_DETAILS.get(symbol_set)
    if known_formula is not None:
        ordered_symbols, coefficients, charges = known_formula
        formula = format_formula(ordered_symbols, coefficients)
        total_mass = sum(
            BY_SYMBOL[symbol][4] * coefficient
            for symbol, coefficient in zip(ordered_symbols, coefficients)
        )
        result = formula, coefficients, charges, total_mass
        FORMULA_CACHE[cache_key] = result
        return result

    polyatomic_formula = find_polyatomic_formula(symbols)
    if polyatomic_formula is not None:
        formula, ordered_symbols, coefficients, charges = polyatomic_formula
        total_mass = sum(
            BY_SYMBOL[symbol][4] * coefficient
            for symbol, coefficient in zip(ordered_symbols, coefficients)
        )
        result = formula, coefficients, charges, total_mass
        FORMULA_CACHE[cache_key] = result
        return result

    calculation_symbols = PREFERRED_FORMULA_ORDERS.get(symbol_set, symbols)
    oxidation_states = tuple(
        oxidation_states_for_symbol(symbol) for symbol in calculation_symbols
    )
    if any(not states for states in oxidation_states):
        FORMULA_CACHE[cache_key] = None
        return None

    candidates = []
    state_options = [range(len(states)) for states in oxidation_states]
    for state_indexes in cartesian_product(state_options):
        charges = tuple(
            states[index]
            for states, index in zip(oxidation_states, state_indexes)
        )
        coefficients = minimum_neutral_coefficients(charges)
        if coefficients is None:
            continue

        # For three- and four-element selections, the smallest valid formula
        # should win.  Binary compounds retain the oxidation-state preference
        # used by the known examples (for example Fe(III) over Fe(II)).
        if len(symbols) == 2:
            score = (sum(state_indexes), sum(coefficients), coefficients)
        else:
            score = (sum(coefficients), sum(state_indexes), coefficients)
        candidates.append((score, charges, coefficients))

    if not candidates:
        FORMULA_CACHE[cache_key] = None
        return None

    _, charges, coefficients = min(candidates, key=lambda candidate: candidate[0])
    ordered_symbols, coefficients, charges = reorder_formula_parts(
        calculation_symbols, coefficients, charges
    )
    formula = format_formula(ordered_symbols, coefficients)
    total_mass = sum(
        BY_SYMBOL[symbol][4] * coefficient
        for symbol, coefficient in zip(ordered_symbols, coefficients)
    )
    result = formula, coefficients, charges, total_mass
    FORMULA_CACHE[cache_key] = result
    return result


def dropdown_option_rects(button_rect, font):
    """Връща правоъгълниците на опциите под бутона на менюто."""
    row_height = max(30, font.get_height() + 12)
    return [
        pygame.Rect(
            button_rect.left,
            button_rect.bottom + index * row_height,
            button_rect.width,
            row_height,
        )
        for index in range(len(DROPDOWN_OPTIONS))
    ]


def drop_down_menu(surface, font, button_rect, selected_category, is_open):
    """Рисува меню за избор на категория и връща правоъгълниците на опциите."""
    pygame.draw.rect(surface, SURFACE, button_rect, border_radius=9)
    pygame.draw.rect(surface, BORDER, button_rect, width=1, border_radius=9)
    selected_label = next(
        label for category, label in DROPDOWN_OPTIONS if category == selected_category
    )
    draw_text(
        surface,
        font,
        selected_label,
        TEXT,
        (button_rect.left + 10, button_rect.centery),
        "midleft",
    )
    arrow_x = button_rect.right - 15
    arrow_y = button_rect.centery
    arrow_points = (
        [(arrow_x - 5, arrow_y - 2), (arrow_x + 5, arrow_y - 2), (arrow_x, arrow_y + 3)]
        if not is_open
        else [(arrow_x - 5, arrow_y + 2), (arrow_x + 5, arrow_y + 2), (arrow_x, arrow_y - 3)]
    )
    pygame.draw.polygon(surface, MUTED, arrow_points)

    if is_open:
        option_rects = dropdown_option_rects(button_rect, font)
        mouse_position = pygame.mouse.get_pos()
        for (category, label), rect in zip(DROPDOWN_OPTIONS, option_rects):
            hovered = rect.collidepoint(mouse_position)
            if hovered:
                background = mix_color(SURFACE_ALT, ACCENT, 0.22)
                border_color = mix_color(BORDER, ACCENT, 0.65)
                label_font = get_font_at_size(
                    font.get_point_size() + 1,
                    font.get_bold(),
                )
            else:
                background = SURFACE_ALT if category == selected_category else SURFACE
                border_color = BORDER
                label_font = font
            pygame.draw.rect(surface, background, rect)
            pygame.draw.rect(surface, border_color, rect, width=1)
            draw_text(
                surface,
                label_font,
                label,
                TEXT,
                (rect.left + 10, rect.centery),
                "midleft",
            )


def draw_formula(surface, formula, base_font, subscript_font, color, position):
    """Изчертава формула с по-малки и по-ниско разположени цифри."""
    x, y = position
    for character in formula:
        if character.isdigit():
            font = subscript_font
            character_y = y + round(base_font.get_height() * 0.38)
        else:
            font = base_font
            character_y = y

        image = font.render(character, True, color)
        surface.blit(image, (x, character_y))
        x += image.get_width()


def draw_mathematical_combine_panel(surface, layout, fonts, selected_numbers):
    """Показва формула, изчислена чрез уравновесяване на зарядите."""
    panel = make_workspace_panel_rect(surface, layout, height=190)

    pulse = 0.72 + 0.28 * pulse_wave(pygame.time.get_ticks(), 500)
    draw_glow_rect(surface, panel, ACCENT, border_radius=12, strength=pulse)
    pygame.draw.rect(surface, SURFACE, panel, border_radius=12)
    pygame.draw.rect(
        surface,
        mix_color(ACCENT, TEXT, 0.16),
        panel,
        width=2,
        border_radius=12,
    )
    draw_text(
        surface,
        fonts["group"],
        "КОМБИНИРАНЕ",
        TEXT,
        (panel.left + 16, panel.top + 12),
        "topleft",
    )
    draw_text(
        surface,
        fonts["small"],
        "Избери до четири елемента. Зарядите се уравновесяват до нула.",
        MUTED,
        (panel.left + 16, panel.top + 36),
        "topleft",
    )

    selected = [ELEMENTS[number - 1] for number in sorted(selected_numbers)]
    symbols = tuple(element[1] for element in selected)
    calculation = (
        calculate_balanced_formula(symbols)
        if 2 <= len(selected) <= 4
        else None
    )
    formula_card = pygame.Rect(
        panel.left + 10,
        panel.top + 64,
        panel.width - 20,
        48,
    )
    pygame.draw.rect(
        surface,
        mix_color(SURFACE_ALT, ACCENT, 0.16),
        formula_card,
        border_radius=10,
    )
    pygame.draw.rect(
        surface,
        mix_color(BORDER, ACCENT, 0.35),
        formula_card,
        width=1,
        border_radius=10,
    )
    selected_text = " + ".join(symbols) if symbols else "Няма избрани елементи"
    draw_text(
        surface,
        fonts["info_title"],
        selected_text,
        ACCENT if selected else MUTED,
        (panel.left + 16, panel.top + 67),
        "topleft",
    )

    if calculation is not None:
        formula = calculation[0]
        selected_width = fonts["info_title"].size(selected_text)[0]
        equals_x = panel.left + 16 + selected_width + 14
        draw_text(
            surface,
            fonts["info_symbol"],
            "=",
            TEXT,
            (equals_x, panel.top + 61),
            "topleft",
        )
        draw_formula(
            surface,
            formula,
            fonts["info_symbol"],
            fonts["info_subscript"],
            (116, 220, 155),
            (equals_x + fonts["info_symbol"].size("=")[0] + 14, panel.top + 61),
        )

    result_lines = []
    result_color = MUTED
    if len(selected) < 2:
        result_lines.append("Избери поне два различни елемента.")
    elif len(selected) > 4:
        result_lines.append("Избери не повече от четири елемента.")
    else:
        if calculation is None:
            result_lines.append("Не е намерена неутрална формула за тези елементи.")
            result_lines.append("Опитай друга комбинация от елементи.")
            result_color = (245, 190, 110)
        else:
            formula, coefficients, charges, total_mass = calculation
            known_compound = next(
                (
                    item
                    for item in KNOWN_COMPOUNDS
                    if item[0] == frozenset(symbols)
                ),
                None,
            )
            if known_compound:
                result_lines.append(f"Съединение: {known_compound[2]}")
            else:
                result_lines.append("Резултат: неутрално съединение")
            result_lines.extend(
                (
                    f"Състав: {sum(coefficients)} атома",
                    f"Баланс на зарядите: {format_charge_balance(coefficients, charges)}",
                    f"Обща атомна маса: {total_mass:.3f} u",
                )
            )
            result_color = (116, 220, 155)

    result_y = panel.top + 111
    for line in result_lines[:4]:
        for wrapped_line in wrap_text(fonts["small"], line, panel.width - 32)[:2]:
            draw_text(
                surface,
                fonts["small"],
                wrapped_line,
                result_color,
                (panel.left + 16, result_y),
                "topleft",
            )
            result_y += fonts["small"].get_linesize() + 2

    draw_text(
        surface,
        fonts["small"],
        "ESC: изчисти избора",
        MUTED,
        (panel.right - 16, panel.bottom - 12),
        "bottomright",
    )


def make_layout(width, height):
    """Избира размера и мястото на клетките според размера на прозореца."""
    gap = 4
    title_space = 120
    bottom_margin = 38
    cell_width = max(44, (width - 64 - 17 * gap) // 18)
    row_count = VISIBLE_PERIODS + 2
    gap_count = row_count - 1
    usable_height = max(
        row_count * 42 + gap_count * gap,
        height - title_space - bottom_margin,
    )
    available_cell_height = (usable_height - gap_count * gap) // row_count
    cell_height = min(available_cell_height, max(44, round(cell_width * 1.25)))
    grid_width = 18 * cell_width + 17 * gap
    grid_height = row_count * cell_height + gap_count * gap
    left = (width - grid_width) // 2
    top = title_space + max(0, (height - title_space - bottom_margin - grid_height) // 2)
    lanthanide_y = top + VISIBLE_PERIODS * (cell_height + gap)
    actinide_y = lanthanide_y + cell_height + gap
    return {
        "gap": gap,
        "cell_width": cell_width,
        "cell_height": cell_height,
        "left": left,
        "top": top,
        "lanthanide_y": lanthanide_y,
        "actinide_y": actinide_y,
    }


@lru_cache(maxsize=4096)
def render_text_cached(font, value, color):
    """Reuse rendered text surfaces instead of rasterizing the same labels every frame."""
    return font.render(value, True, color)


def draw_text(surface, font, value, color, position, anchor="topleft"):
    """Пише текст на екрана на зададеното място."""
    image = render_text_cached(font, value, color)
    rect = image.get_rect()

    if anchor == "center":
        rect.center = position
    elif anchor == "midtop":
        rect.midtop = position
    elif anchor == "midbottom":
        rect.midbottom = position
    elif anchor == "midleft":
        rect.midleft = position
    elif anchor == "midright":
        rect.midright = position
    elif anchor == "topright":
        rect.topright = position
    elif anchor == "bottomleft":
        rect.bottomleft = position
    elif anchor == "bottomright":
        rect.bottomright = position
    else:
        rect.topleft = position

    surface.blit(image, rect)


def draw_background(surface, tick_ms):
    """Draw a subtle animated laboratory-style background."""
    width, height = surface.get_size()
    surface.fill(BACKGROUND)
    grid_step = 80
    grid_offset = round((tick_ms * 0.06) % grid_step)
    overlay = BACKGROUND_OVERLAY_CACHE.get((width, height))
    if overlay is None:
        BACKGROUND_OVERLAY_CACHE.clear()
        overlay = pygame.Surface((width, height), pygame.SRCALPHA)
        BACKGROUND_OVERLAY_CACHE[(width, height)] = overlay
    else:
        overlay.fill((0, 0, 0, 0))
    for x in range(-height, width + height, grid_step):
        pygame.draw.line(
            overlay,
            (40, 93, 140, 13),
            (x + grid_offset, 0),
            (x + grid_offset + height, height),
            1,
        )
    for y in range(-width, height + width, grid_step):
        pygame.draw.line(
            overlay,
            (40, 93, 140, 10),
            (0, y + grid_offset),
            (width, y + grid_offset + width // 5),
            1,
        )

    pulse = pulse_wave(tick_ms, 900)
    for center, color in (
        ((width - 120, 120), (43, 134, 235)),
        ((110, height - 110), (92, 77, 224)),
    ):
        for radius in range(170, 20, -25):
            alpha = round((5 + pulse * 8) * (1 - radius / 200))
            pygame.draw.circle(overlay, (*color, alpha), center, radius)

    for index in range(34):
        star_x = (index * 137 + 43) % max(1, width)
        star_y = (index * 79 + 31) % max(1, height)
        star_alpha = 18 + round(12 * pulse_wave(tick_ms + index * 111, 700))
        pygame.draw.circle(overlay, (151, 211, 255, star_alpha), (star_x, star_y), 1)

    surface.blit(overlay, (0, 0))


def mix_color(base, accent, amount=0.19):
    """Смесва два цвята за мек фон на елементите."""
    return tuple(
        round(base[i] * (1 - amount) + accent[i] * amount)
        for i in range(3)
    )


def draw_glow_rect(surface, rect, color, border_radius=10, strength=1.0):
    """Draw a soft glow behind a rounded rectangle."""
    for spread, alpha in ((14, 12), (9, 20), (5, 34)):
        cache_key = (rect.width, rect.height, color, spread, alpha,
                     border_radius, round(strength, 1))
        glow = GLOW_SURFACE_CACHE.get(cache_key)
        if glow is None:
            if len(GLOW_SURFACE_CACHE) >= 512:
                GLOW_SURFACE_CACHE.clear()
            glow = pygame.Surface(
                (rect.width + spread * 2, rect.height + spread * 2),
                pygame.SRCALPHA,
            )
            glow_color = (*color, round(alpha * strength))
            pygame.draw.rect(
                glow, glow_color, glow.get_rect(),
                border_radius=border_radius + spread,
            )
            GLOW_SURFACE_CACHE[cache_key] = glow
        surface.blit(glow, (rect.left - spread, rect.top - spread))


@lru_cache(maxsize=1024)
def get_element_name_layout(name, base_font, max_width):
    """Find a native-size font and lines that display the complete element name."""
    name_font = base_font
    while name_font.size(name)[0] > max_width and name_font.get_point_size() > 6:
        name_font = get_font_at_size(
            name_font.get_point_size() - 1,
            name_font.get_bold(),
        )

    if name_font.size(name)[0] <= max_width:
        return name_font, (name,)

    possible_splits = []
    for split_at in range(1, len(name)):
        first_line = name[:split_at]
        second_line = name[split_at:]
        if (
            name_font.size(first_line)[0] <= max_width
            and name_font.size(second_line)[0] <= max_width
        ):
            possible_splits.append(
                (
                    abs(name_font.size(first_line)[0] - name_font.size(second_line)[0]),
                    first_line,
                    second_line,
                )
            )

    if possible_splits:
        _, first_line, second_line = min(possible_splits)
        return name_font, (first_line, second_line)

    lines = []
    current_line = ""
    for character in name:
        candidate = current_line + character
        if current_line and name_font.size(candidate)[0] > max_width:
            lines.append(current_line)
            current_line = character
        else:
            current_line = candidate
    if current_line:
        lines.append(current_line)
    return name_font, tuple(lines)


@lru_cache(maxsize=512)
def get_static_element_surface(
    number,
    width,
    height,
    number_font,
    radioactive_font,
    symbol_font,
    name_font,
):
    """Render an unchanged element tile once per layout and reuse it."""
    _, symbol, name, category = ELEMENTS[number - 1][:4]
    accent = CATEGORY_COLORS[category]
    tile = pygame.Rect(0, 0, width, height)
    tile_color = mix_color(SURFACE_ALT, accent, 0.16)
    image = pygame.Surface(tile.size, pygame.SRCALPHA)
    pygame.draw.rect(image, tile_color, tile, border_radius=7)
    pygame.draw.line(
        image,
        mix_color(tile_color, (255, 255, 255), 0.12),
        (tile.left + 7, tile.top + 2),
        (tile.right - 7, tile.top + 2),
        1,
    )
    pygame.draw.rect(image, BORDER, tile, width=1, border_radius=7)
    pygame.draw.rect(
        image,
        accent,
        pygame.Rect(tile.left + 5, tile.top + 4, max(3, tile.width - 10), 3),
        border_radius=2,
    )

    number_top = tile.top + 7
    draw_text(
        image,
        number_font,
        str(number),
        MUTED,
        (tile.centerx, number_top),
        "midtop",
    )
    if number in RADIOACTIVE_ELEMENTS:
        radioactive_top = number_top + (
            number_font.get_height() - radioactive_font.get_height()
        ) // 2
        draw_text(
            image,
            radioactive_font,
            "☢",
            accent,
            (tile.right - 3, radioactive_top),
            "topright",
        )
    draw_text(
        image,
        symbol_font,
        symbol,
        TEXT,
        (tile.centerx, tile.centery - 1),
        "center",
    )
    fitted_name_font, name_lines = get_element_name_layout(
        name,
        name_font,
        tile.width - 6,
    )
    if len(name_lines) == 1:
        draw_text(
            image,
            fitted_name_font,
            name_lines[0],
            TEXT,
            (tile.centerx, tile.bottom - 7),
            "midbottom",
        )
    else:
        line_height = fitted_name_font.get_linesize()
        first_line_y = tile.bottom - 2 - line_height * len(name_lines)
        for line_index, line in enumerate(name_lines):
            draw_text(
                image,
                fitted_name_font,
                line,
                TEXT,
                (tile.centerx, first_line_y + line_index * line_height),
                "midtop",
            )
    return image


def draw_element(
    surface,
    element,
    rect,
    fonts,
    hovered=False,
    tick_ms=0,
    animate_orbit=False,
):
    """Рисува тъмна карта на елемент с цветен акцент по категория."""
    number, symbol, name, category = element[:4]
    accent = CATEGORY_COLORS[category]
    tile = pygame.Rect(rect)
    scan_position = (tick_ms % 12000) / 12000 * len(ELEMENTS)
    scan_distance = abs(number - 1 - scan_position)
    scan_distance = min(scan_distance, len(ELEMENTS) - scan_distance)
    scan_intensity = (
        0.5 + 0.5 * math.cos(scan_distance * math.pi / 6)
        if scan_distance < 6
        else 0.0
    )
    if not hovered and scan_intensity == 0:
        image = get_static_element_surface(
            number,
            tile.width,
            tile.height,
            fonts["number"],
            fonts["radioactive"],
            fonts["symbol"],
            fonts["name"],
        )
        surface.blit(image, tile.topleft)
        return

    pulse = pulse_wave(tick_ms, 900)
    tile_color = mix_color(
        SURFACE_ALT,
        accent,
        0.16 + scan_intensity * 0.08
        if not hovered
        else 0.24 + pulse * 0.05 + scan_intensity * 0.04,
    )
    border_color = (
        accent
        if hovered
        else mix_color(BORDER, accent, scan_intensity * 0.7)
    )

    if hovered:
        draw_glow_rect(
            surface,
            tile,
            accent,
            border_radius=7,
            strength=0.95 + pulse * 0.5,
        )
    elif scan_intensity > 0.25:
        draw_glow_rect(
            surface,
            tile,
            accent,
            border_radius=7,
            strength=0.3 + scan_intensity * 0.45,
        )
    pygame.draw.rect(surface, tile_color, tile, border_radius=7)
    # Subtle inner highlight adds a cleaner frosted-glass finish.
    pygame.draw.line(
        surface,
        mix_color(tile_color, (255, 255, 255), 0.12),
        (tile.left + 7, tile.top + 2),
        (tile.right - 7, tile.top + 2),
        1,
    )
    pygame.draw.rect(surface, border_color, tile, width=2 if hovered else 1, border_radius=7)
    accent_bar = pygame.Rect(tile.left + 5, tile.top + 4, max(3, tile.width - 10), 3)
    bar_color = mix_color(accent, TEXT, scan_intensity * 0.72)
    pygame.draw.rect(surface, bar_color, accent_bar, border_radius=2)

    if animate_orbit and hovered and tile.width >= 36 and tile.height >= 38:
        orbit_center = (tile.width // 2, tile.height // 2)
        orbit_width = max(24, tile.width - 16)
        orbit_height = max(10, round(tile.height * 0.34))
        orbit_rect = pygame.Rect(0, 0, orbit_width, orbit_height)
        orbit_rect.center = orbit_center
        angle = (tick_ms % 2600) * math.tau / 2600
        for orbit_angle, phase in ((0, 0), (60, 2.1), (-60, 4.2)):
            orbit_surface = pygame.Surface(tile.size, pygame.SRCALPHA)
            orbit_color = (*accent, 52 + round(pulse * 28))
            pygame.draw.ellipse(orbit_surface, orbit_color, orbit_rect, width=1)
            electron_angle = angle + phase
            electron_x = round(
                orbit_center[0] + math.cos(electron_angle) * orbit_width * 0.44
            )
            electron_y = round(
                orbit_center[1] + math.sin(electron_angle) * orbit_height * 0.44
            )
            pygame.draw.circle(
                orbit_surface,
                (*accent, 36),
                (electron_x, electron_y),
                4,
            )
            pygame.draw.circle(
                orbit_surface,
                (*accent, 220),
                (electron_x, electron_y),
                2,
            )
            rotated_orbit = pygame.transform.rotate(orbit_surface, orbit_angle)
            surface.blit(rotated_orbit, rotated_orbit.get_rect(center=tile.center))

    number_color = MUTED
    number_font = fonts["number"]
    number_top = tile.top + 7
    draw_text(surface, number_font, str(number), number_color, (tile.centerx, number_top), "midtop")
    if number in RADIOACTIVE_ELEMENTS:
        radioactive_font = fonts["radioactive"]
        radioactive_top = number_top + (
            number_font.get_height() - radioactive_font.get_height()
        ) // 2
        draw_text(
            surface,
            radioactive_font,
            "☢",
            accent,
            (tile.right - 3, radioactive_top),
            "topright",
        )
    draw_text(surface, fonts["symbol"], symbol, TEXT, (tile.centerx, tile.centery - 1), "center")
    name_font, name_lines = get_element_name_layout(
        name,
        fonts["name"],
        tile.width - 6,
    )
    if len(name_lines) == 1:
        draw_text(
            surface,
            name_font,
            name_lines[0],
            TEXT,
            (tile.centerx, tile.bottom - 7),
            "midbottom",
        )
    else:
        line_height = name_font.get_linesize()
        first_line_y = tile.bottom - 2 - line_height * len(name_lines)
        for line_index, line in enumerate(name_lines):
            draw_text(
                surface,
                name_font,
                line,
                TEXT,
                (tile.centerx, first_line_y + line_index * line_height),
                "midtop",
            )


# ============================================================================
# Рисуване на периодичната таблица
# ============================================================================
def get_element_rects(layout, selected_category=None, search_query=""):
    """Намира клетките, които отговарят на категория и търсене."""
    cw, ch, gap = layout["cell_width"], layout["cell_height"], layout["gap"]
    left, top = layout["left"], layout["top"]
    element_rects = {}

    for period, row in enumerate(PERIOD_ROWS[:VISIBLE_PERIODS]):
        y = top + period * (ch + gap)
        for group, symbol in enumerate(row):
            if symbol:
                element_number = BY_SYMBOL[symbol][0]
                element_rects[element_number] = pygame.Rect(
                    left + group * (cw + gap), y, cw, ch
                )

    for row_y, start in (
        (layout["lanthanide_y"], 57),
        (layout["actinide_y"], 89),
    ):
        for index, number in enumerate(range(start, start + 15)):
            element_rects[number] = pygame.Rect(
                left + (index + 2) * (cw + gap), row_y, cw, ch
            )

    if selected_category is not None:
        element_rects = {
            number: rect
            for number, rect in element_rects.items()
            if ELEMENTS[number - 1][3] == selected_category
        }
    if normalize_search_text(search_query):
        matching_numbers = set(find_matching_element_numbers(search_query))
        element_rects = {
            number: rect
            for number, rect in element_rects.items()
            if number in matching_numbers
        }
    return element_rects


def draw_table(
    surface,
    layout,
    fonts,
    hovered_element_number=None,
    selected_category=None,
    search_query="",
    element_rects=None,
    tick_ms=0,
):
    """Рисува номерата на редовете, колоните и филтрираните елементи."""
    cw, ch, gap = layout["cell_width"], layout["cell_height"], layout["gap"]
    left, top = layout["left"], layout["top"]
    group_label_y = max(top - 20, HEADER_DIVIDER_Y + 2)

    for group in range(1, 19):
        x = left + (group - 1) * (cw + gap) + cw // 2
        draw_text(surface, fonts["group"], f"{group:02}", MUTED, (x, group_label_y), "midtop")
    for period in range(1, VISIBLE_PERIODS + 1):
        y = top + (period - 1) * (ch + gap) + ch // 2
        draw_text(surface, fonts["group"], str(period), MUTED, (left - 17, y), "center")

    for row_y, category, label in (
        (layout["lanthanide_y"], "lanthanide", "ЛАНТАНОИДИ"),
        (layout["actinide_y"], "actinide", "АКТИНОИДИ"),
    ):
        tag_rect = pygame.Rect(left, row_y, 2 * cw + gap, ch)
        tag_color = mix_color(SURFACE, CATEGORY_COLORS[category], 0.28)
        tag_border = CATEGORY_COLORS[category]
        pygame.draw.rect(surface, tag_color, tag_rect, border_radius=7)
        pygame.draw.rect(surface, tag_border, tag_rect, width=1, border_radius=7)
        draw_text(surface, fonts["small"], label, TEXT, tag_rect.center, "center")

    if element_rects is None:
        element_rects = get_element_rects(layout, selected_category, search_query)
    for number, rect in element_rects.items():
        if number != hovered_element_number:
            draw_element(surface, ELEMENTS[number - 1], rect, fonts, tick_ms=tick_ms)

    if hovered_element_number in element_rects:
        draw_element(
            surface,
            ELEMENTS[hovered_element_number - 1],
            element_rects[hovered_element_number],
            fonts,
            hovered=True,
            tick_ms=tick_ms,
            animate_orbit=True,
        )


def get_category_legend_geometry(layout, fonts):
    """Return the legend panel and clickable rectangles for each category."""
    cw, ch, gap = (
        layout["cell_width"],
        layout["cell_height"],
        layout["gap"],
    )
    left, top = layout["left"], layout["top"]
    padding = 8
    columns = 2
    rows = (len(CATEGORY_COLORS) + columns - 1) // columns
    swatch_size = max(10, min(14, cw // 5))
    row_height = max(swatch_size, fonts["small"].get_height()) + 5
    heading_height = fonts["group"].get_height() + 7
    panel_width = 10 * cw - 12
    panel_height = padding * 2 + heading_height + rows * row_height

    empty_space_left = left + 2 * (cw + gap)
    empty_space_width = 10 * cw + 9 * gap
    panel_x = empty_space_left + (empty_space_width - panel_width) // 2
    empty_space_center_y = top + 2 * ch + gap
    panel_y = empty_space_center_y - panel_height // 2
    panel = pygame.Rect(panel_x, panel_y, panel_width, panel_height)

    column_width = (panel.width - 2 * padding) // columns
    entries_top = panel.top + padding + heading_height
    entries = []
    for index, (category, color) in enumerate(CATEGORY_COLORS.items()):
        column, row = divmod(index, rows)
        entry_x = panel.left + padding + column * column_width
        row_top = entries_top + row * row_height
        entry_rect = pygame.Rect(entry_x, row_top, column_width, row_height)
        swatch = pygame.Rect(
            entry_x,
            row_top + (row_height - swatch_size) // 2,
            swatch_size,
            swatch_size,
        )
        entries.append((category, color, entry_rect, swatch))
    return panel, entries


def get_category_legend_category(layout, fonts, position):
    """Return the category whose legend entry contains a screen position."""
    _, entries = get_category_legend_geometry(layout, fonts)
    return next(
        (
            category
            for category, _, entry_rect, _ in entries
            if entry_rect.collidepoint(position)
        ),
        None,
    )


def draw_category_legend(surface, layout, fonts, selected_category=None):
    """Рисува кутийката, която обяснява кой цвят към коя категория е."""
    cw, ch, gap = (
        layout["cell_width"],
        layout["cell_height"],
        layout["gap"],
    )
    left, top = layout["left"], layout["top"]
    padding = 8
    columns = 2
    rows = (len(CATEGORY_COLORS) + columns - 1) // columns
    swatch_size = max(10, min(14, cw // 5))
    row_height = max(swatch_size, fonts["small"].get_height()) + 5
    heading_height = fonts["group"].get_height() + 7
    panel_width = 10 * cw - 12
    panel_height = padding * 2 + heading_height + rows * row_height

    # Поставяй легендата в средата на празната зона между периоди 2 и 3.
    empty_space_left = left + 2 * (cw + gap)
    empty_space_width = 10 * cw + 9 * gap
    panel_x = empty_space_left + (empty_space_width - panel_width) // 2
    empty_space_center_y = top + 2 * ch + gap
    panel_y = empty_space_center_y - panel_height // 2
    panel = pygame.Rect(panel_x, panel_y, panel_width, panel_height)
    pygame.draw.rect(surface, SURFACE, panel, border_radius=10)
    pygame.draw.rect(surface, BORDER, panel, width=1, border_radius=10)
    draw_text(
        surface,
        fonts["group"],
        "ЦВЕТОВЕ ПО КАТЕГОРИИ",
        TEXT,
        (panel.centerx, panel.top + padding),
        "midtop",
    )

    column_width = (panel.width - 2 * padding) // columns
    entries_top = panel.top + padding + heading_height
    column = 0
    row = 0
    for category, color in CATEGORY_COLORS.items():
        entry_x = panel.left + padding + column * column_width
        row_top = entries_top + row * row_height
        swatch = pygame.Rect(
            entry_x,
            row_top + (row_height - swatch_size) // 2,
            swatch_size,
            swatch_size,
        )
        pygame.draw.rect(surface, color, swatch)
        border = tuple(max(0, channel - 42) for channel in color)
        pygame.draw.rect(surface, border, swatch, width=1)
        draw_text(
            surface,
            fonts["small"],
            CATEGORY_LABELS_BG[category],
            TEXT,
            (swatch.right + 6, row_top + row_height // 2),
            "midleft",
        )

        row += 1
        if row == rows:
            row = 0
            column += 1


def draw_interactive_category_legend(
    surface,
    layout,
    fonts,
    selected_category=None,
):
    """Draw category entries with hover and selected states."""
    panel, entries = get_category_legend_geometry(layout, fonts)
    padding = 8
    heading_height = fonts["group"].get_height() + 7
    mouse_position = pygame.mouse.get_pos()

    pygame.draw.rect(surface, SURFACE, panel, border_radius=10)
    pygame.draw.rect(surface, BORDER, panel, width=1, border_radius=10)
    draw_text(
        surface,
        fonts["group"],
        "ЦВЕТОВЕ ПО КАТЕГОРИИ",
        TEXT,
        (panel.centerx, panel.top + padding),
        "midtop",
    )

    for category, color, entry_rect, swatch in entries:
        hovered = entry_rect.collidepoint(mouse_position)
        selected = category == selected_category
        if hovered or selected:
            background = mix_color(SURFACE_ALT, color, 0.24 if selected else 0.12)
            border_color = color if selected else mix_color(BORDER, color, 0.7)
            highlight_rect = entry_rect.inflate(-2, -2)
            pygame.draw.rect(surface, background, highlight_rect, border_radius=4)
            pygame.draw.rect(surface, border_color, highlight_rect, width=1, border_radius=4)

        pygame.draw.rect(surface, color, swatch)
        border = tuple(max(0, channel - 42) for channel in color)
        pygame.draw.rect(surface, border, swatch, width=1)
        draw_text(
            surface,
            fonts["small"],
            CATEGORY_LABELS_BG[category],
            TEXT,
            (swatch.right + 6, entry_rect.centery),
            "midleft",
        )


def wrap_text(font, text, max_width):
    """Разделя текст на редове, така че всеки ред да се побира в зададената ширина."""
    words = text.split()
    lines = []
    current_line = ""
    for word in words:
        candidate = f"{current_line} {word}".strip()
        if current_line and font.size(candidate)[0] > max_width:
            lines.append(current_line)
            current_line = word
        else:
            current_line = candidate
    if current_line:
        lines.append(current_line)
    return lines


def fit_text_to_width(font, text, max_width):
    """Съкращава текст с многоточие, за да се побере в една линия."""
    if font.size(text)[0] <= max_width:
        return text
    shortened = text
    while len(shortened) > 1 and font.size(shortened + "…")[0] > max_width:
        shortened = shortened[:-1]
    return shortened + "…"


def make_workspace_panel_rect(surface, layout, height=190, margin=12):
    """Връща правоъгълник в празното централно място на таблицата."""
    cell_width = layout["cell_width"]
    gap = layout["gap"]
    row_pitch = layout["cell_height"] + gap
    empty_left = layout["left"] + 2 * (cell_width + gap)
    empty_width = 10 * cell_width + 10 * gap
    panel_width = min(surface.get_width() - 40, empty_width - margin)
    panel_height = min(height, surface.get_height() - 2 * margin)
    preferred_top = layout["top"] + (3 * row_pitch - panel_height) // 2
    panel_top = max(
        margin,
        min(preferred_top, surface.get_height() - panel_height - margin),
    )
    return pygame.Rect(
        empty_left + (empty_width - panel_width) // 2,
        panel_top,
        panel_width,
        panel_height,
    )


def draw_panel_shell(surface, panel, title, fonts, accent=ACCENT):
    """Рисува общ фон, светеща рамка и заглавие за информационен панел."""
    pulse = 0.72 + 0.28 * pulse_wave(pygame.time.get_ticks(), 500)
    draw_glow_rect(surface, panel, accent, border_radius=12, strength=pulse)
    pygame.draw.rect(surface, SURFACE, panel, border_radius=12)
    pygame.draw.rect(
        surface,
        mix_color(accent, TEXT, 0.16),
        panel,
        width=2,
        border_radius=12,
    )
    draw_text(
        surface,
        fonts["group"],
        title,
        TEXT,
        (panel.left + 16, panel.top + 12),
        "topleft",
    )


def draw_panel_divider(surface, panel, y, color=BORDER):
    """Рисува фина разделителна линия в панел."""
    pygame.draw.line(
        surface,
        color,
        (panel.left + 16, y),
        (panel.right - 16, y),
        1,
    )


def draw_stat_card(surface, rect, label, value, detail, fonts, color):
    """Рисува малка карта със статистическа стойност."""
    pygame.draw.rect(surface, SURFACE_ALT, rect, border_radius=8)
    pygame.draw.rect(
        surface,
        mix_color(BORDER, color, 0.45),
        rect,
        width=1,
        border_radius=8,
    )
    pygame.draw.rect(
        surface,
        color,
        pygame.Rect(rect.left, rect.top, 3, rect.height),
        border_radius=2,
    )

    value_width = fonts["stat_value"].size(value)[0]
    label_width_limit = max(28, rect.width - value_width - 32)
    label = fit_text_to_width(
        fonts["stat_label"],
        label,
        label_width_limit,
    )
    draw_text(
        surface,
        fonts["stat_label"],
        label,
        MUTED,
        (rect.left + 12, rect.centery),
        "midleft",
    )
    draw_text(
        surface,
        fonts["stat_value"],
        value,
        TEXT,
        (
            rect.left + 12 + fonts["stat_label"].size(label)[0] + 7,
            rect.centery,
        ),
        "midleft",
    )
    draw_text(
        surface,
        fonts["stat_label"],
        fit_text_to_width(fonts["stat_label"], detail, rect.width - 24),
        color,
        (rect.right - 9, rect.bottom - 5),
        "bottomright",
    )


def get_statistics_cards(statistics):
    """Подготвя шест карти за статистическия панел."""
    lightest = statistics["lightest"]
    heaviest = statistics["heaviest"]
    top_category = get_top_categories(statistics["category_counts"], 1)[0]
    return (
        ("ЕЛЕМЕНТИ", str(statistics["total"]), "общо", ACCENT),
        (
            "РАДИОАКТИВНИ",
            str(statistics["radioactive_count"]),
            "маркирани",
            (235, 164, 75),
        ),
        ("НАЙ-ЛЕК", lightest[1], format_mass(lightest[4]), (63, 205, 164)),
        ("НАЙ-ТЕЖЪК", heaviest[1], format_mass(heaviest[4]), (220, 116, 91)),
        (
            "НАЙ-ГОЛЯМА КАТЕГОРИЯ",
            str(top_category[1]),
            CATEGORY_LABELS_BG[top_category[0]],
            (177, 119, 255),
        ),
        (
            "СРЕДНА МАСА",
            f"{statistics['mass_average']:.1f}",
            "u на елемент",
            (220, 190, 83),
        ),
    )


def draw_statistics_footer(surface, panel, statistics, fonts):
    """Показва кратка обобщаваща статистика под картите."""
    top_period = get_top_periods(statistics["period_counts"], 1)[0]
    footer = (
        f"Диапазон на масите: {statistics['mass_range']:.3f} u  •  "
        f"Най-много елементи: период {top_period[0]} ({top_period[1]})"
    )
    draw_text(
        surface,
        fonts["stat_label"],
        fit_text_to_width(fonts["stat_label"], footer, panel.width - 32),
        MUTED,
        (panel.left + 16, panel.bottom - 12),
        "bottomleft",
    )


def draw_statistics_panel(surface, layout, fonts):
    """Рисува статистика за всички елементи."""
    panel = make_workspace_panel_rect(surface, layout, height=190)
    draw_panel_shell(surface, panel, "СТАТИСТИКА НА ТАБЛИЦАТА", fonts, ACCENT)
    statistics = calculate_table_statistics()
    cards = get_statistics_cards(statistics)
    card_gap = 6
    card_width = (panel.width - 32 - card_gap) // 2
    card_height = 37
    first_row_y = panel.top + 40

    for index, card in enumerate(cards):
        row = index // 2
        column = index % 2
        card_rect = pygame.Rect(
            panel.left + 16 + column * (card_width + card_gap),
            first_row_y + row * (card_height + card_gap),
            card_width,
            card_height,
        )
        draw_stat_card(
            surface,
            card_rect,
            card[0],
            card[1],
            card[2],
            fonts,
            card[3],
        )

    draw_statistics_footer(surface, panel, statistics, fonts)


def get_help_rows():
    """Връща обясненията за клавишните комбинации."""
    return (
        ("ESC", "Изчиства избора или затваря панел"),
        ("C", "Отваря комбиниране на елементи"),
        ("I", "Отваря статистика на таблицата"),
        ("F1", "Отваря този панел с помощ"),
        ("S", "Активира търсенето"),
        ("ENTER", "Избира първия резултат"),
        ("BACKSPACE", "Изтрива знак от търсенето"),
        ("Мишка", "Избира елемент или категория"),
    )


def draw_help_row(surface, panel, fonts, shortcut, description, row_index):
    """Рисува един ред от панела с клавишни комбинации."""
    row_height = fonts["small"].get_linesize() + 2
    row_y = panel.top + 42 + row_index * row_height
    key_width = 76
    key_rect = pygame.Rect(panel.left + 16, row_y, key_width, row_height - 2)
    pygame.draw.rect(surface, SURFACE_ALT, key_rect, border_radius=5)
    pygame.draw.rect(surface, BORDER, key_rect, width=1, border_radius=5)
    draw_text(
        surface,
        fonts["small"],
        shortcut,
        ACCENT,
        key_rect.center,
        "center",
    )
    draw_text(
        surface,
        fonts["small"],
        description,
        TEXT,
        (key_rect.right + 10, key_rect.centery),
        "midleft",
    )


def draw_help_panel(surface, layout, fonts):
    """Рисува панел с инструкции за управление."""
    panel = make_workspace_panel_rect(surface, layout, height=190)
    draw_panel_shell(surface, panel, "ПОМОЩ И КЛАВИШИ", fonts, (177, 119, 255))
    rows = get_help_rows()
    for row_index, (shortcut, description) in enumerate(rows):
        draw_help_row(surface, panel, fonts, shortcut, description, row_index)


def get_search_bar_rect(width):
    """Връща правоъгълника на полето за търсене в заглавната зона."""
    search_width = min(320, max(250, width - 580))
    return pygame.Rect(28, HEADER_SEARCH_Y, search_width, 28)


def draw_search_bar(surface, width, fonts, state, now_ms):
    """Рисува поле за търсене и броя на намерените елементи."""
    search_rect = get_search_bar_rect(width)
    border_color = ACCENT if state.search_active else BORDER
    background = mix_color(SURFACE, ACCENT, 0.08 if state.search_active else 0.03)
    pygame.draw.rect(surface, background, search_rect, border_radius=7)
    pygame.draw.rect(surface, border_color, search_rect, width=1, border_radius=7)

    available_text_width = search_rect.width - 20
    query = state.search_query or "Търсене по име, символ или номер"
    if state.search_query and state.search_active:
        visible_query = state.search_query
        while (
            visible_query
            and fonts["search"].size("…" + visible_query)[0] > available_text_width
        ):
            visible_query = visible_query[1:]
        query = ("…" if visible_query != state.search_query else "") + visible_query
    else:
        query = fit_text_to_width(
            fonts["search"],
            query,
            available_text_width,
        )
    text_color = TEXT if state.search_query else MUTED
    draw_text(
        surface,
        fonts["search"],
        query,
        text_color,
        (search_rect.left + 10, search_rect.centery),
        "midleft",
    )

    if state.search_active and (now_ms // 500) % 2 == 0:
        cursor_x = min(
            search_rect.right - 7,
            search_rect.left + 10 + fonts["search"].size(query)[0] + 2,
        )
        pygame.draw.line(
            surface,
            ACCENT,
            (cursor_x, search_rect.top + 7),
            (cursor_x, search_rect.bottom - 7),
            2,
        )

    if state.search_query:
        matching_numbers = find_matching_element_numbers(state.search_query)
        result_count = sum(
            1
            for number in matching_numbers
            if (
                state.selected_category is None
                or ELEMENTS[number - 1][3] == state.selected_category
            )
        )
        draw_text(
            surface,
            fonts["stat_label"],
            get_search_result_label(state.search_query, result_count),
            ACCENT if result_count else (245, 190, 110),
            (search_rect.right + 10, search_rect.centery),
            "midleft",
        )


# ============================================================================
# Прозорец с информация за избран елемент
# ============================================================================
def make_info_panel_rect(surface):
    """Изчислява правоъгълника на информационния панел в центъра на прозореца."""
    browser_window = getattr(platform, "window", None) if IS_WEB else None
    if browser_window is not None:
        viewport_width = int(browser_window.innerWidth)
        viewport_height = int(browser_window.innerHeight)
        if (
            viewport_width < surface.get_width()
            or viewport_height < surface.get_height()
        ):
            panel_width = min(560, surface.get_width() - 48, viewport_width - 24)
            panel_height = min(560, surface.get_height() - 48, viewport_height - 24)
            return pygame.Rect(
                int(browser_window.scrollX) + (viewport_width - panel_width) // 2,
                int(browser_window.scrollY) + (viewport_height - panel_height) // 2,
                panel_width,
                panel_height,
            )

    panel_width = min(560, surface.get_width() - 48)
    panel_height = min(440, surface.get_height() - 48)
    return pygame.Rect(
        (surface.get_width() - panel_width) // 2,
        (surface.get_height() - panel_height) // 2,
        panel_width,
        panel_height,
    )


def make_close_button_rect(panel):
    """Връща правоъгълника на бутона за затваряне в горния десен ъгъл на панела."""
    return pygame.Rect(panel.right - 42, panel.top + 14, 28, 28)


def draw_info_panel_frame(surface, panel, close_button, fonts):
    """Рисува заоблената карта и бутона за затваряне."""
    pygame.draw.rect(surface, SURFACE, panel, border_radius=14)
    pygame.draw.rect(surface, BORDER, panel, width=2, border_radius=14)
    pygame.draw.rect(surface, SURFACE_ALT, close_button, border_radius=8)
    draw_text(
        surface,
        fonts["info_close"],
        "x",
        MUTED,
        close_button.center,
        "center",
    )


def draw_element_identity(surface, panel, number, symbol, name, fonts):
    """Показва символа, българското и латинското име и атомния номер."""
    title = fit_text_to_width(fonts["info_title"], name, panel.width - 170)
    draw_text(
        surface,
        fonts["info_symbol"],
        symbol,
        TEXT,
        (panel.left + 26, panel.top + 20),
        "topleft",
    )
    draw_text(
        surface,
        fonts["info_title"],
        title,
        TEXT,
        (panel.left + 112, panel.top + 24),
        "topleft",
    )
    draw_text(
        surface,
        fonts["info_body"],
        f"На латински: {ELEMENT_NAMES_LATIN[number]}",
        MUTED,
        (panel.left + 114, panel.top + 64),
        "topleft",
    )
    draw_text(
        surface,
        fonts["info_body"],
        f"Атомен номер: {number}",
        MUTED,
        (panel.left + 114, panel.top + 96),
        "topleft",
    )


def draw_element_category(surface, panel, category, fonts, top_offset, max_width):
    """Показва цветната отметка и името на категорията на елемента."""
    category_y = panel.top + top_offset
    category_swatch = pygame.Rect(panel.left + 28, category_y + 4, 16, 16)
    color = CATEGORY_COLORS[category]
    pygame.draw.rect(surface, color, category_swatch)
    pygame.draw.rect(
        surface,
        color,
        category_swatch,
        width=1,
    )
    label_x = category_swatch.right + 9
    text_width = max_width - (label_x - panel.left)
    lines = wrap_text(
        fonts["info_body"],
        f"Категория: {CATEGORY_LABELS_BG[category]}",
        text_width,
    )
    for line_index, line in enumerate(lines):
        draw_text(
            surface,
            fonts["info_body"],
            line,
            TEXT,
            (
                label_x,
                category_y + line_index * fonts["info_body"].get_linesize(),
            ),
            "topleft",
        )
    return len(lines)


ELECTRON_SHELL_FILL_ORDER = (
    (1, 2),
    (2, 2), (2, 6),
    (3, 2), (3, 6),
    (4, 2), (3, 10), (4, 6),
    (5, 2), (4, 10), (5, 6),
    (6, 2), (4, 14), (5, 10), (6, 6),
    (7, 2), (5, 14), (6, 10), (7, 6),
)


@lru_cache(maxsize=128)
def get_electron_shells(atomic_number):
    """Return the number of electrons in each occupied principal shell."""
    remaining = atomic_number
    shell_counts = {}
    for shell_number, subshell_capacity in ELECTRON_SHELL_FILL_ORDER:
        if remaining <= 0:
            break
        electrons = min(remaining, subshell_capacity)
        shell_counts[shell_number] = shell_counts.get(shell_number, 0) + electrons
        remaining -= electrons
    return tuple(shell_counts[shell] for shell in sorted(shell_counts))


def draw_electron_diagram(
    surface,
    panel,
    number,
    symbol,
    category,
    fonts,
    tick_ms=0,
    compact=False,
):
    """Draw a compact Bohr-style electron-shell diagram."""
    shell_counts = get_electron_shells(number)
    accent = CATEGORY_COLORS[category]
    if compact:
        center = (panel.centerx, panel.top + panel.height - 110)
        title_y = panel.top + panel.height - 190
        max_radius = 40
        nucleus_radius = 10
    else:
        center = (panel.right - 145, panel.top + 244)
        title_y = panel.top + 154
        max_radius = 70
        nucleus_radius = 15
    radius_step = (
        (max_radius - nucleus_radius) / max(1, len(shell_counts))
    )

    draw_text(
        surface,
        fonts["group"],
        "ЕЛЕКТРОННИ СЛОЕВЕ",
        TEXT,
        (center[0], title_y),
        "midtop",
    )

    for shell_index, electron_count in enumerate(shell_counts, start=1):
        radius = round(nucleus_radius + shell_index * radius_step)
        ring_color = mix_color(BORDER, accent, 0.45)
        pygame.draw.circle(surface, ring_color, center, radius, width=1)
        for electron_index in range(electron_count):
            angle = (
                (2 * math.pi * electron_index / electron_count)
                - math.pi / 2
                + tick_ms * (0.00045 + shell_index * 0.00008)
            )
            electron_position = (
                round(center[0] + math.cos(angle) * radius),
                round(center[1] + math.sin(angle) * radius),
            )
            pygame.draw.circle(surface, accent, electron_position, 3)

    pygame.draw.circle(surface, SURFACE_ALT, center, nucleus_radius)
    pygame.draw.circle(surface, accent, center, nucleus_radius, width=2)
    draw_text(surface, fonts["small"], symbol, TEXT, center, "center")
    draw_text(
        surface,
        fonts["stat_label"],
        f"{number}",
        MUTED,
        (center[0], center[1] + 20),
        "midtop",
    )
    draw_text(
        surface,
        fonts["stat_label"],
        "Слоеве: " + " • ".join(str(count) for count in shell_counts),
        MUTED,
        (center[0], panel.bottom - 10),
        "midbottom",
    )


def draw_element_properties(
    surface,
    panel,
    mass,
    description,
    fonts,
    top_offset,
    max_width=None,
):
    """Показва физичните свойства и атомната маса на елемента."""
    properties_y = panel.top + top_offset
    draw_text(
        surface,
        fonts["info_label"],
        "Физични свойства",
        TEXT,
        (panel.left + 28, properties_y),
        "topleft",
    )
    description_font = fonts["info_body"]
    description_y = properties_y + fonts["info_label"].get_linesize() + 7
    description_width = max_width or panel.width - 56
    for line in wrap_text(description_font, description, description_width):
        draw_text(
            surface,
            description_font,
            line,
            MUTED,
            (panel.left + 28, description_y),
            "topleft",
        )
        description_y += description_font.get_linesize() + 3

    draw_text(
        surface,
        description_font,
        f"Атомна маса: {mass:g} u",
        MUTED,
        (panel.left + 28, description_y + 5),
        "topleft",
    )


def draw_element_info(surface, element, fonts, source_rect, progress, tick_ms=0):
    """Анимира картата с информация от клетката на избрания елемент."""
    number, symbol, name, category, mass, description = element
    target_panel = make_info_panel_rect(surface)
    compact_panel = target_panel.width < 500
    short_panel = target_panel.height < 430
    panel_surface = pygame.Surface(target_panel.size, pygame.SRCALPHA)
    panel = pygame.Rect(0, 0, *target_panel.size)
    close_button = make_close_button_rect(panel)

    draw_info_panel_frame(panel_surface, panel, close_button, fonts)
    draw_element_identity(panel_surface, panel, number, symbol, name, fonts)
    period, group, block = element_period_and_block(number)
    fact_font = fonts["info_body"]
    shell_counts = get_electron_shells(number)
    shell_summary = " · ".join(str(count) for count in shell_counts)
    detail_width = (
        panel.width - 56
        if compact_panel or short_panel
        else min(300, panel.width - 260)
    )
    detail_y = 118 if short_panel else 132
    detail_rows = (
        f"Период: {period} · Група: {group} · {block}",
        f"Протони: {number} · Електрони: {number}",
        "Електрони по слоеве (модел):",
        shell_summary,
    )
    for row in detail_rows:
        lines = wrap_text(fact_font, row, detail_width)
        for line in lines:
            draw_text(
                panel_surface,
                fact_font,
                line,
                MUTED,
                (panel.left + 28, panel.top + detail_y),
                "topleft",
            )
            detail_y += fact_font.get_linesize()
        detail_y += 3

    category_y = detail_y + 2
    category_line_count = draw_element_category(
        panel_surface,
        panel,
        category,
        fonts,
        category_y,
        detail_width,
    )
    properties_y = (
        category_y
        + category_line_count * fact_font.get_linesize()
        + 8
    )
    draw_element_properties(
        panel_surface,
        panel,
        mass,
        description,
        fonts,
        properties_y,
        max_width=detail_width,
    )
    if not short_panel and (not compact_panel or panel.height >= 500):
        draw_electron_diagram(
            panel_surface,
            panel,
            number,
            symbol,
            category,
            fonts,
            tick_ms,
            compact=compact_panel,
        )

    progress = max(0.0, min(1.0, progress))
    eased = progress * progress * (3 - 2 * progress)
    alpha = round(115 * eased)
    overlay = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    overlay.fill((3, 7, 16, alpha))
    surface.blit(overlay, (0, 0))

    scale = 0.08 + 0.92 * eased
    width = max(1, round(target_panel.width * scale))
    height = max(1, round(target_panel.height * scale))
    image = pygame.transform.smoothscale(panel_surface, (width, height))
    start_center = source_rect.center
    end_center = target_panel.center
    center = (
        round(start_center[0] + (end_center[0] - start_center[0]) * eased),
        round(start_center[1] + (end_center[1] - start_center[1]) * eased),
    )
    image_rect = image.get_rect(center=center)

    shadow = pygame.Surface((width + 16, height + 16), pygame.SRCALPHA)
    pygame.draw.rect(
        shadow,
        (15, 23, 42, round(45 * eased)),
        shadow.get_rect().inflate(-16, -16),
        border_radius=max(2, round(10 * scale)),
    )
    surface.blit(shadow, (image_rect.left - 8, image_rect.top + 2))
    surface.blit(image, image_rect)


class AppState:
    """Съхранява цялото променливо състояние на приложението."""

    def __init__(self):
        self.fonts = None
        self.font_cell_size = None
        self.selected_element_number = None
        self.selected_element_rect = None
        self.panel_animation_started_at = 0
        self.panel_animation_duration = INFO_PANEL_ANIMATION_MS
        self.panel_animation_from = 0.0
        self.panel_animation_to = 0.0
        self.dropdown_open = False
        self.selected_category = None
        self.combine_mode = False
        self.selected_elements = set()
        self.active_option = None
        self.search_query = ""
        self.search_active = False


def update_fonts_for_layout(state, layout):
    """Create fonts again only when the cell size changes."""
    cell_size = (layout["cell_width"], layout["cell_height"])
    if cell_size != state.font_cell_size:
        state.fonts = make_fonts(*cell_size)
        state.font_cell_size = cell_size
    return state.fonts


def get_info_panel_progress(state, now_ms):
    """Return the progress of the current information-panel transition."""
    elapsed = max(0, now_ms - state.panel_animation_started_at)
    progress = min(1.0, elapsed / state.panel_animation_duration)
    return state.panel_animation_from + (
        state.panel_animation_to - state.panel_animation_from
    ) * progress


def show_element_info(state, number, source_rect, now_ms=None):
    """Open the information panel from the selected element's cell."""
    if now_ms is None:
        now_ms = pygame.time.get_ticks()
    state.selected_element_number = number
    state.selected_element_rect = source_rect.copy()
    state.panel_animation_started_at = now_ms
    state.panel_animation_duration = INFO_PANEL_ANIMATION_MS
    state.panel_animation_from = 0.0
    state.panel_animation_to = 1.0


def clear_element_info(state, now_ms=None):
    """Animate the information panel back into its source cell."""
    if state.selected_element_number is None or state.panel_animation_to == 0.0:
        return
    if now_ms is None:
        now_ms = pygame.time.get_ticks()
    current_progress = get_info_panel_progress(state, now_ms)
    state.panel_animation_from = current_progress
    state.panel_animation_to = 0.0
    state.panel_animation_started_at = now_ms
    state.panel_animation_duration = max(
        1,
        round(INFO_PANEL_ANIMATION_MS * current_progress),
    )


def apply_dropdown_selection(state, option):
    """Apply a category or combination-mode choice from the dropdown."""
    clear_element_info(state)
    state.selected_elements.clear()
    state.active_option = option

    if option == "combine":
        state.combine_mode = True
        state.selected_category = None
    elif option in ("statistics", "help"):
        state.combine_mode = False
        state.selected_category = None
    else:
        state.combine_mode = False
        state.selected_category = option


def find_element_at_position(element_rects, position):
    """Return the atomic number whose cell contains a screen position."""
    return next(
        (
            number
            for number, rect in element_rects.items()
            if rect.collidepoint(position)
        ),
        None,
    )


def handle_combine_click(state, element_rects, position):
    """Toggle an element in the current combination selection."""
    clicked_number = find_element_at_position(element_rects, position)
    if clicked_number is None:
        return

    if clicked_number in state.selected_elements:
        state.selected_elements.remove(clicked_number)
    else:
        state.selected_elements.add(clicked_number)


def handle_dropdown_click(state, dropdown_button, event):
    """Handle a click while the category dropdown is open."""
    option_rects = dropdown_option_rects(
        dropdown_button,
        state.fonts["small"],
    )
    selected_option = next(
        (
            index
            for index, rect in enumerate(option_rects)
            if rect.collidepoint(event.pos)
        ),
        None,
    )
    if selected_option is not None:
        apply_dropdown_selection(
            state,
            DROPDOWN_OPTIONS[selected_option][0],
        )
    state.dropdown_open = False


def handle_info_panel_click(state, screen, position):
    """Close the information panel when X or the outside area is clicked."""
    panel = make_info_panel_rect(screen)
    close_button = make_close_button_rect(panel)
    if close_button.collidepoint(position) or not panel.collidepoint(position):
        clear_element_info(state)


def activate_search(state):
    """Активира полето за търсене и затваря отвореното меню."""
    state.search_active = True
    state.dropdown_open = False
    if hasattr(pygame.key, "start_text_input"):
        pygame.key.start_text_input()


def clear_search(state):
    """Изчиства текста и фокуса на полето за търсене."""
    state.search_query = ""
    state.search_active = False
    SEARCH_CACHE.clear()
    if hasattr(pygame.key, "stop_text_input"):
        pygame.key.stop_text_input()


def select_first_search_result(state, element_rects):
    """Отваря информационния панел за първия резултат от търсенето."""
    matching_numbers = find_matching_element_numbers(state.search_query)
    selected_number = next(
        (number for number in matching_numbers if number in element_rects),
        None,
    )
    if selected_number is None:
        return
    selected_rect = element_rects.get(selected_number)
    if selected_rect is None:
        return

    show_element_info(state, selected_number, selected_rect)
    state.search_active = False
    if hasattr(pygame.key, "stop_text_input"):
        pygame.key.stop_text_input()


def append_search_text(state, text):
    """Добавя само печатаеми знаци към заявката за търсене."""
    accepted_text = "".join(
        character for character in text if character.isprintable()
    )
    if accepted_text:
        state.search_query = (state.search_query + accepted_text)[:32]
        return True
    return False


def handle_search_text_input(state, event):
    """Добавя въведения текст към активното поле за търсене."""
    if not state.search_active or event.type != pygame.TEXTINPUT:
        return False
    return append_search_text(state, event.text)


def handle_search_keydown(state, element_rects, event):
    """Обработва Backspace, Enter и Escape в полето за търсене."""
    if not state.search_active or event.type != pygame.KEYDOWN:
        return False

    if event.key == pygame.K_BACKSPACE:
        state.search_query = state.search_query[:-1]
        return True
    if event.key == pygame.K_RETURN:
        select_first_search_result(state, element_rects)
        return True
    if event.key == pygame.K_ESCAPE:
        if (
            state.selected_element_number is not None
            and state.panel_animation_to != 0.0
        ):
            clear_element_info(state)
            return True
        clear_search(state)
        return True
    return False


def handle_global_shortcut(state, event):
    """Обработва клавишни комбинации, когато търсенето не е активно."""
    if event.type != pygame.KEYDOWN or state.search_active:
        return False

    if event.key == pygame.K_s:
        activate_search(state)
        return True
    if event.key == pygame.K_c:
        apply_dropdown_selection(state, "combine")
        return True
    if event.key == pygame.K_i:
        apply_dropdown_selection(state, "statistics")
        return True
    if event.key == pygame.K_F1:
        apply_dropdown_selection(state, "help")
        return True
    if event.key == pygame.K_a:
        apply_dropdown_selection(state, None)
        return True
    return False


def handle_mouse_click(state, screen, dropdown_button, element_rects, layout, event):
    """Route a left-click to the active part of the interface."""
    if dropdown_button.collidepoint(event.pos):
        state.dropdown_open = not state.dropdown_open
        return

    if get_search_bar_rect(screen.get_width()).collidepoint(event.pos):
        clear_element_info(state)
        activate_search(state)
        return

    if state.dropdown_open:
        handle_dropdown_click(state, dropdown_button, event)
        return

    if (
        state.selected_element_number is None
        and not state.combine_mode
        and state.active_option not in ("statistics", "help")
    ):
        legend_category = get_category_legend_category(
            layout,
            state.fonts,
            event.pos,
        )
        if legend_category is not None:
            option = None if legend_category == state.selected_category else legend_category
            apply_dropdown_selection(state, option)
            return

    if state.combine_mode:
        handle_combine_click(state, element_rects, event.pos)
        return

    if state.selected_element_number is None:
        clicked_number = find_element_at_position(element_rects, event.pos)
        if clicked_number is not None:
            show_element_info(
                state,
                clicked_number,
                element_rects[clicked_number],
            )
        return

    handle_info_panel_click(state, screen, event.pos)


def handle_event(state, screen, dropdown_button, element_rects, layout, event):
    """Handle one pygame event and return the possibly resized screen."""
    if event.type == pygame.QUIT:
        return screen, False

    if event.type == pygame.VIDEORESIZE:
        new_size = (max(900, event.w), max(700, event.h))
        return pygame.display.set_mode(new_size, pygame.RESIZABLE), True

    if handle_search_text_input(state, event):
        return screen, True

    if handle_search_keydown(state, element_rects, event):
        return screen, True

    if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
        if (
            state.selected_element_number is not None
            and state.panel_animation_to != 0.0
        ):
            clear_element_info(state)
            return screen, True
        if state.search_query:
            clear_search(state)
            return screen, True
        if state.combine_mode:
            state.selected_elements.clear()
        return screen, True

    if handle_global_shortcut(state, event):
        return screen, True

    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
        handle_mouse_click(state, screen, dropdown_button, element_rects, layout, event)

    return screen, True


def find_hovered_element(
    element_rects,
    selected_element_number,
    dropdown_open=False,
):
    """Find the element under the cursor only when the table is interactive."""
    if selected_element_number is not None or dropdown_open:
        return None
    return find_element_at_position(element_rects, pygame.mouse.get_pos())


def draw_header(surface, width, fonts, state, now_ms):
    """Draw the application title, subtitle, and divider line."""
    title_y = HEADER_TITLE_Y
    draw_text(
        surface,
        fonts["title"],
        "ПЕРИОДИЧНА ТАБЛИЦА",
        TEXT,
        (HEADER_MARGIN, title_y),
        "topleft",
    )
    draw_text(
        surface,
        fonts["subtitle"],
        "118 ЕЛЕМЕНТА  •  ХИМИЧНИ СВОЙСТВА  •  ИНТЕРАКТИВНА ТАБЛИЦА",
        MUTED,
        (HEADER_MARGIN, title_y + 38),
        "topleft",
    )
    pygame.draw.line(
        surface,
        ACCENT,
        (HEADER_MARGIN, HEADER_DIVIDER_Y),
        (width - HEADER_MARGIN, HEADER_DIVIDER_Y),
        1,
    )
    draw_search_bar(surface, width, fonts, state, now_ms)


def draw_selected_elements(surface, state, element_rects, tick_ms=0):
    """Redraw selected combination elements with their active highlight."""
    for number in state.selected_elements:
        if number in element_rects:
            draw_element(
                surface,
                ELEMENTS[number - 1],
                element_rects[number],
                state.fonts,
                hovered=True,
                tick_ms=tick_ms,
            )


def draw_scene(
    screen,
    layout,
    dropdown_button,
    element_rects,
    state,
    hovered_element_number,
    now_ms,
):
    """Draw one complete application frame."""
    width = screen.get_width()
    draw_background(screen, now_ms)
    draw_header(screen, width, state.fonts, state, now_ms)
    draw_table(
        screen,
        layout,
        state.fonts,
        hovered_element_number,
        state.selected_category,
        state.search_query,
        element_rects,
        now_ms,
    )

    if state.active_option == "statistics":
        draw_statistics_panel(screen, layout, state.fonts)
    elif state.active_option == "help":
        draw_help_panel(screen, layout, state.fonts)
    elif state.combine_mode:
        draw_selected_elements(screen, state, element_rects, now_ms)
        draw_mathematical_combine_panel(
            screen,
            layout,
            state.fonts,
            state.selected_elements,
        )
    else:
        draw_interactive_category_legend(
            screen,
            layout,
            state.fonts,
            state.selected_category,
        )

    drop_down_menu(
        screen,
        state.fonts["small"],
        dropdown_button,
        state.active_option,
        state.dropdown_open,
    )

    if state.selected_element_number is not None:
        animation_progress = get_info_panel_progress(state, now_ms)
        if animation_progress > 0 and state.selected_element_rect is not None:
            draw_element_info(
                screen,
                ELEMENTS[state.selected_element_number - 1],
                state.fonts,
                state.selected_element_rect,
                animation_progress,
                now_ms,
            )
        elif state.panel_animation_to == 0.0:
            state.selected_element_number = None
            state.selected_element_rect = None


async def main():
    """Стартира приложението и управлява главния цикъл."""
    pygame.init()
    pygame.display.set_caption("Периодична таблица")
    display_size = get_web_display_size() if IS_WEB else (WIDTH, HEIGHT)
    display_flags = 0 if IS_WEB else pygame.RESIZABLE
    screen = pygame.display.set_mode(display_size, display_flags)
    clock = pygame.time.Clock()
    state = AppState()
    running = True

    cached_layout_key = None
    layout = None
    cached_rects_key = None
    element_rects = {}
    next_web_resize_check = 0

    try:
        while running:
            if IS_WEB:
                now_ms = pygame.time.get_ticks()
                if now_ms >= next_web_resize_check:
                    resized_display = get_web_display_size()
                    if resized_display != screen.get_size():
                        screen = pygame.display.set_mode(
                            resized_display, display_flags
                        )
                    next_web_resize_check = now_ms + 250

            width, height = screen.get_size()
            layout_key = (width, height)
            if layout_key != cached_layout_key:
                layout = make_layout(width, height)
                cached_layout_key = layout_key
                cached_rects_key = None

            dropdown_button = pygame.Rect(
                width - HEADER_MARGIN - 286,
                22,
                286,
                38,
            )
            update_fonts_for_layout(state, layout)

            rects_key = (
                width, height, state.selected_category,
                normalize_search_text(state.search_query),
            )
            if rects_key != cached_rects_key:
                element_rects = get_element_rects(
                    layout, state.selected_category, state.search_query
                )
                cached_rects_key = rects_key

            for event in pygame.event.get():
                screen, running = handle_event(
                    state, screen, dropdown_button, element_rects, layout, event
                )
                if not running:
                    break

            if not running:
                break

            # Rebuild geometry only if an event changed the filters or window size.
            width, height = screen.get_size()
            layout_key = (width, height)
            rects_key = (
                width, height, state.selected_category,
                normalize_search_text(state.search_query),
            )
            if layout_key != cached_layout_key:
                layout = make_layout(width, height)
                cached_layout_key = layout_key
                update_fonts_for_layout(state, layout)
            if rects_key != cached_rects_key:
                element_rects = get_element_rects(
                    layout, state.selected_category, state.search_query
                )
                cached_rects_key = rects_key

            dropdown_button = pygame.Rect(
                width - HEADER_MARGIN - 286,
                22,
                286,
                38,
            )
            hovered_element_number = find_hovered_element(
                element_rects,
                state.selected_element_number,
                state.dropdown_open,
            )
            draw_scene(
                screen, layout, dropdown_button, element_rects, state,
                hovered_element_number, pygame.time.get_ticks(),
            )
            pygame.display.flip()
            clock.tick(FPS)
            await asyncio.sleep(0)
    finally:
        pygame.quit()


# Стартиране на програмата
# ============================================================================
if __name__ == "__main__":
    asyncio.run(main())