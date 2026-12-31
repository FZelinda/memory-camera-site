#!/usr/bin/env python3
"""Generate Memory Camera official static site, privacy policies, SEO/GEO guides, sitemap, robots.txt, and llms files."""
from __future__ import annotations

import json
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path('/Users/pop/AppProjects/memory-camera-site')
BASE = 'https://fzelinda.github.io/memory-camera-site/'
STORE_HERO = 'https://apps.apple.com/app/apple-store/id6801863462?pt=128472736&ct=site_hero&mt=8'
STORE_GUIDE = 'https://apps.apple.com/app/apple-store/id6801863462?pt=128472736&ct=site_guide&mt=8'
STORE_FAQ = 'https://apps.apple.com/app/apple-store/id6801863462?pt=128472736&ct=site_faq&mt=8'
ISSUES_URL = 'https://github.com/FZelinda/memory-camera-site/issues'
ISSUES_NEW = 'https://github.com/FZelinda/memory-camera-site/issues/new?labels=support&title=%5BSupport%5D%20'
EULA_URL = 'https://www.apple.com/legal/internet-services/itunes/dev/stdeula/'

GSC_HTML_NAME = 'google14c0579f9c2ea410.html'
GSC_META = '6ckuYgA-H_st6WnQswsfoFCp-GzOmgFS46ZTRTE8CY0'
BING_CODE = 'E3DF154D175765FCAAF51F216A55A5FB'
INDEXNOW_KEY = 'e3df154d175765fcaaf51f216a55a5fb'

ALL_URLS: list[str] = []


class TagBalanceChecker(HTMLParser):
    VOID = {'meta', 'link', 'img', 'br', 'hr', 'wbr', 'input'}

    def __init__(self, rel_path: str):
        super().__init__()
        self.rel_path = rel_path
        self.stack: list[str] = []

    def handle_starttag(self, tag: str, attrs):
        if tag not in self.VOID:
            self.stack.append(tag)

    def handle_endtag(self, tag: str):
        if tag in self.VOID:
            return
        if not self.stack or self.stack[-1] != tag:
            raise AssertionError(f'{self.rel_path}: mismatched </{tag}> stack={self.stack[-4:]}')
        self.stack.pop()


def url_for(rel_file: str) -> str:
    if rel_file == 'index.html':
        return BASE
    if rel_file.endswith('/index.html'):
        return BASE + rel_file[:-len('index.html')]
    return BASE + rel_file


def depth_prefix(rel_file: str) -> str:
    parts = Path(rel_file).parts
    return '../' * (len(parts) - 1)


def json_ld(obj: dict) -> str:
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False, separators=(',', ':')) + '</script>'


LANG_HOMES = [
    ('en', 'English', 'index.html'),
    ('zh-Hans', '简体中文', 'zh-hans.html'),
    ('zh-Hant', '繁體中文', 'zh-hant.html'),
    ('ja', '日本語', 'ja.html'),
    ('ko', '한국어', 'ko.html'),
    ('de', 'Deutsch', 'de.html'),
    ('fr', 'Français', 'fr.html'),
    ('es', 'Español', 'es.html'),
]

HOME_HREFLANGS = ''.join(
    f'<link rel="alternate" hreflang="{code}" href="{url_for(fname)}">' for code, _, fname in LANG_HOMES
) + f'<link rel="alternate" hreflang="x-default" href="{BASE}">'


def software_jsonld(url: str, name: str, desc: str, in_lang: str, store_url: str) -> dict:
    return {
        '@context': 'https://schema.org',
        '@type': 'SoftwareApplication',
        'name': name,
        'alternateName': [
            'Memory Camera: Photo Stamps',
            '回忆邮票相机',
            '回憶郵票相機',
            '思い出切手カメラ',
            '추억 우표 카메라',
            'Fotomarken-Kamera',
            'Caméra Timbre',
            'Cámara Sello',
        ],
        'applicationCategory': 'PhotographyApplication',
        'operatingSystem': 'iOS, iPadOS',
        'url': url,
        'downloadUrl': store_url,
        'installUrl': store_url,
        'inLanguage': in_lang,
        'isAccessibleForFree': True,
        'description': desc,
        'featureList': [
            '18 perforated photo stamp layouts (6 free, 12 Pro) across Portrait, Square, Landscape, and Wide formats',
            '15 print looks (3 free, 12 Pro) plus customizable paper color themes and optional title, date, and place captions',
            '1,086 connected collage sheet layouts supporting 2 to 15 photos (3 free layouts per photo count, full catalog with Pro)',
            'Page-turning Memory Books with 12 binding editions, loose sheet mode, and cover gallery',
            'Transparent PNG stamp sticker export with Pro',
            'On-device image processing, no account sign-up, zero ads, no cross-app tracking, optional private iCloud sync',
        ],
        'offers': [
            {'@type': 'Offer', 'price': '0', 'priceCurrency': 'USD', 'description': 'Free tier: 5 stamps/day, 2 albums, 6 stamp layouts, 3 print looks, 3 connected layouts per photo count, and free Memory Book previews'},
            {'@type': 'Offer', 'price': '2.99', 'priceCurrency': 'USD', 'description': 'Memory Camera Pro Monthly auto-renewable subscription'},
            {'@type': 'Offer', 'price': '14.99', 'priceCurrency': 'USD', 'description': 'Memory Camera Pro Yearly auto-renewable subscription'},
            {'@type': 'Offer', 'price': '29.99', 'priceCurrency': 'USD', 'description': 'Memory Camera Pro Lifetime one-time non-consumable purchase'},
        ],
        'author': {'@type': 'Person', 'name': 'FZelinda', 'url': 'https://github.com/FZelinda'},
        'sameAs': ['https://apps.apple.com/app/id6801863462', 'https://github.com/FZelinda/memory-camera-site'],
    }


def render_shell(
    *,
    rel_file: str,
    html_lang: str,
    title: str,
    description: str,
    hreflang_html: str,
    schemas: list[dict],
    brand_name: str,
    brand_href: str,
    nav_items: list[tuple[str, str, bool]],
    current_lang_label: str,
    lang_links: list[tuple[str, str, str, bool]],
    body_html: str,
    footer_left: str,
    footer_links: list[tuple[str, str]],
    skip_label: str = 'Skip to content',
    nav_aria: str = 'Primary',
) -> str:
    prefix = depth_prefix(rel_file)
    canon = url_for(rel_file)
    schema_tags = ''.join(json_ld(s) for s in schemas)
    nav_html = ''.join(
        f'<a href="{href}"{" aria-current=\"page\"" if cur else ""}>{label}</a>'
        for href, label, cur in nav_items
    )
    menu_html = ''.join(
        f'<a href="{href}" lang="{code}" hreflang="{code}"{" aria-current=\"page\"" if cur else ""}>{label}</a>'
        for code, label, href, cur in lang_links
    )
    foot_html = ''.join(f'<a href="{href}">{label}</a>' for href, label in footer_links)

    doc = (
        f'<!doctype html>\n<html lang="{html_lang}">\n<head>\n'
        f'<meta charset="utf-8">\n<meta name="viewport" content="width=device-width,initial-scale=1">\n'
        f'<title>{title}</title>\n<meta name="description" content="{description}">\n'
        f'<meta name="theme-color" content="#f7f0e5">\n'
        f'<meta name="apple-itunes-app" content="app-id=6801863462">\n'
        f'<meta name="google-site-verification" content="{GSC_META}">\n'
        f'<meta name="msvalidate.01" content="{BING_CODE}">\n'
        f'<meta property="og:type" content="website">\n'
        f'<meta property="og:title" content="{title}">\n'
        f'<meta property="og:description" content="{description}">\n'
        f'<meta property="og:url" content="{canon}">\n'
        f'<meta property="og:image" content="{BASE}assets/sheet-life.jpg">\n'
        f'<link rel="canonical" href="{canon}">\n{hreflang_html}\n'
        f'<link rel="icon" type="image/png" href="{prefix}assets/favicon.png">\n'
        f'<link rel="apple-touch-icon" href="{prefix}assets/icon-180.png">\n'
        f'<link rel="stylesheet" href="{prefix}assets/site.css">\n'
        f'{schema_tags}\n</head>\n<body>\n'
        f'<a class="skip" href="#main">{skip_label}</a>\n'
        f'<header class="nav"><div class="nav-inner">'
        f'<a class="brand" href="{brand_href}">'
        f'<img src="{prefix}assets/icon-180.png" alt="{brand_name}" width="40" height="40">'
        f'<span>{brand_name}</span></a>'
        f'<nav class="navlinks" aria-label="{nav_aria}">{nav_html}</nav>'
        f'<details class="locale"><summary>{current_lang_label} ▾</summary><nav class="lang-menu" aria-label="Language">{menu_html}</nav></details>'
        f'</div></header>\n'
        f'<main id="main">{body_html}</main>\n'
        f'<footer><div class="wrap footer-inner"><span>{footer_left}</span>'
        f'<div class="footer-links">{foot_html}</div></div></footer>\n'
        f'</body>\n</html>\n'
    )
    checker = TagBalanceChecker(rel_file)
    checker.feed(doc)
    checker.close()
    assert 'weatherpop.github.io' not in doc, f'Legacy host leaked into {rel_file}'
    assert 'stampmuse.app' not in doc, f'Unconfigured mail domain leaked into {rel_file}'
    out_path = ROOT / rel_file
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(doc, encoding='utf-8')
    ALL_URLS.append(canon)
    return canon


HOME_COPY = {
    'en': {
        'file': 'index.html', 'html_lang': 'en', 'label': 'English', 'brand': 'Memory Camera',
        'title': 'Memory Camera — Turn Photos into Perforated Stamps & Memory Books (iOS)',
        'desc': 'Turn iPhone & iPad photos into realistic perforated stamps, 1,086 connected collage sheets, transparent PNG cutouts, and page-turning Memory Books. Edited privately on device.',
        'eyebrow': 'OFFICIAL iPHONE & iPAD APP · NO ADS · ON-DEVICE',
        'h1': 'Turn everyday photos into stamps &amp; memory books.',
        'lead': 'Memory Camera turns camera shots and library photos into tactile perforated stamps with paper grain, captions, connected collage sheets, and page-turning keepsake books.',
        'cta_dl': 'Download on the App Store', 'cta_guide': 'Explore Photo Stamps', 'cta_priv': 'Privacy Policy',
        'meta': 'For iPhone and iPad (App Store ID: 6801863462). Free core creator with optional Memory Camera Pro plans. No Android or APK version exists.',
        'trust': ['On-device photo processing', 'No account required', 'Zero ads or cross-app tracking'],
        'mascot': 'Postie, the Memory Camera studio stamp companion',
        'feat_eye': 'WHAT IT MAKES', 'feat_h2': 'From one favorite shot to a bound collection.',
        'feat_sub': 'Start with 5 free saved stamps a day and 2 albums, preview any book layout freely, and optionally sync saved stamps across your Apple devices.',
        'cards': [
            ('01 · STAMPS', 'Perforated Photo Stamps', '18 stamp templates (6 free, 12 Pro) and 15 tactile print looks (3 free, 12 Pro) with optional title, date, and place captions.', 'assets/stamp-en.jpg'),
            ('02 · COLLAGES', '1,086 Connected Sheets', 'Arrange 2 to 15 stamps on seamless perforated collage sheets—with 3 free compositions per count and 1,086 layouts with Pro.', 'assets/sheet-life.jpg'),
            ('03 · BOOKS & STICKERS', 'Memory Books & PNG Cutouts', 'Browse 12 tactile bindings plus Loose Sheet mode and 15 paper themes. Export single cards or transparent PNG cutouts with Pro.', 'assets/book-en.jpg'),
        ],
        'free_h2': 'Free features vs. Memory Camera Pro',
        'free_p': 'No free trial is offered; all paid plans (Monthly US$2.99, Yearly US$14.99, Lifetime US$29.99; regional pricing shown in App Store) unlock the same Pro feature set.',
        'rows': [
            ('Daily Stamps & Albums', 'Up to 5 saved stamps/day, 2 albums', 'Unlimited stamps & albums'),
            ('Stamp Layouts & Print Looks', '6 stamp layouts, 3 print looks', 'All 18 layouts & 15 print looks'),
            ('Connected Collage Sheets', '3 free compositions per photo count (2–15 photos)', 'All 1,086 connected-sheet layouts'),
            ('Memory Books', 'Create & preview all bindings and edits freely', 'Save new books, save edits & export new versions'),
            ('Transparent PNG & iCloud', 'Single stamp export included', 'Transparent PNG sticker export & optional iCloud sync'),
        ],
        'guides_h2': 'Guides, FAQ & Policies',
        'guides': [
            ('Photo Stamps & 1,086 Sheets', 'Read the Stamp & Collage Guide →', 'photo-stamps.html'),
            ('Page-Turning Memory Books', 'Read the Memory Books Guide →', 'memory-books.html'),
            ('FAQ, Transparent PNG & Pro', 'Open the FAQ & Troubleshooting →', 'faq.html'),
        ],
        'sup_title': 'Need help restoring Pro, checking Permissions, or iCloud Sync?',
        'sup_desc': 'Open Settings inside the app to restore purchases or check sync state. You can also report reproducible bugs via public GitHub Issues—never share personal receipts or private photos publicly.',
        'sup_btn1': 'Open FAQ & Troubleshooting', 'sup_btn2': 'Report an Issue on GitHub',
        'nav': [('photo-stamps.html', 'Photo Stamps'), ('memory-books.html', 'Memory Books'), ('faq.html', 'FAQ'), ('privacy/en/', 'Privacy')],
        'priv_href': 'privacy/en/', 'priv_label': 'Privacy Policy',
        'foot': '© 2027 FZelinda · Memory Camera (App ID 6801863462)', 'skip': 'Skip to content',
    },
    'zh-Hans': {
        'file': 'zh-hans.html', 'html_lang': 'zh-CN', 'label': '简体中文', 'brand': '回忆邮票相机',
        'title': '回忆邮票相机 — 照片变齿孔邮票与可翻页回忆书（iOS 官方主页）',
        'desc': '将 iPhone 与 iPad 照片做成拟真齿孔邮票、1086 种连票拼贴、透明背景 PNG 贴纸与可翻阅回忆集。编辑全程在设备本地完成，无广告、不追踪。',
        'eyebrow': 'iPhone 与 iPad 官方应用 · 无广告 · 本地处理',
        'h1': '把日常照片，做成齿孔邮票与可翻页回忆集。',
        'lead': '拍照或选图一键生成有纸感与齿孔边缘的数字邮票，加上照片标题、日期和地点，排成连票拼贴或装订成书。',
        'cta_dl': '前往 App Store 下载', 'cta_guide': '查看邮票与连票指南', 'cta_priv': '阅读隐私政策',
        'meta': '仅上架 Apple App Store（App ID: 6801863462），支持 iPhone 与 iPad，暂无官方安卓或 APK 版本。核心做邮票与预览功能免费，无试用期。',
        'trust': ['设备端本地编辑照片', '无需注册账号', '无第三方广告与跨 App 追踪'],
        'mascot': '小邮票工作室伙伴 Postie',
        'feat_eye': '核心创作体验', 'feat_h2': '从一枚珍藏邮票，到整本旅行记忆书。',
        'feat_sub': '免费每日可保存 5 枚邮票与 2 本相册，所有回忆集装帧与排版均可免费预览效果，可选开启私人 iCloud 同步。',
        'cards': [
            ('01 · 照片邮票', '18 种邮票版式与 15 种印刷质感', '内置 18 种版式（免费 6 种 / Pro 12 种）与 15 种印刷质感（免费 3 种 / Pro 12 种），支持自选标题、日期与地点，空白标题自动隐藏留白。', 'assets/stamp-zh.jpg'),
            ('02 · 连票拼贴', '1,086 种邮票连票排版', '一次选择 2–15 枚照片做成无割裂的整张连票；每个张数默认免费 3 种实用版式，Pro 解锁全部 1,086 种连票排版。', 'assets/sheet-life.jpg'),
            ('03 · 回忆集与透明图', '翻书回忆集与透明 PNG 贴纸', '提供 12 种装帧书册与散张连票模式、15 种纸张主题；Pro 解锁保存/导出回忆集及透明背景 PNG 导出。', 'assets/book-zh.jpg'),
        ],
        'free_h2': '免费额度与 Pro 会员对比（无免费试用）',
        'free_p': '中国区参考定价：月度 ¥12/月、年度 ¥68/年、终身买断 ¥128（US 区 $2.99 / $14.99 / $29.99，实际价格以 App Store 显示为准）。',
        'rows': [
            ('每日邮票与相册额度', '每天保存 5 枚邮票，最多 2 本相册', '无限制作与无限相册'),
            ('版式与印刷质感', '6 种邮票版式，3 种印刷色调', '全部 18 种版式与 15 种印刷色调'),
            ('连票拼贴纸', '每个照片数量提供 3 种免费排版', '解锁全部 1,086 种连票排版'),
            ('可翻页回忆集', '12 种装帧与散张排版均可免费编辑预览', '保存新回忆集、保存修改与导出新版本'),
            ('透明 PNG 与 iCloud', '支持单张常规分享', '透明背景 PNG 贴纸导出与私人 iCloud 同步'),
        ],
        'guides_h2': '中文功能指南与常见问题',
        'guides': [
            ('照片变邮票与 1,086 种连票', '阅读邮票制作与拼贴指南 →', 'zh-photo-stamps.html'),
            ('旅行回忆集与装帧画廊', '阅读回忆书翻页指南 →', 'zh-memory-books.html'),
            ('常见问题与隐私边界解答', '查看中文 FAQ 与排错 →', 'zh-faq.html'),
        ],
        'sup_title': '恢复购买、权限设置或 iCloud 同步遇到问题？',
        'sup_desc': '可在应用内「设置 → Pro」点击恢复购买。若需反馈问题或提交 Bug，请附设备型号、iOS 版本和复现步骤至 GitHub 公开讨论区；请勿上传私人照片、收据或付款凭证。',
        'sup_btn1': '查看中文常见问题', 'sup_btn2': '在 GitHub 提交问题',
        'nav': [('zh-photo-stamps.html', '邮票与连票'), ('zh-memory-books.html', '回忆集'), ('zh-faq.html', '常见问题'), ('privacy/zh-hans/', '隐私政策')],
        'priv_href': 'privacy/zh-hans/', 'priv_label': '隐私政策',
        'foot': '© 2027 FZelinda · 回忆邮票相机官方支持（App ID 6801863462）', 'skip': '跳到正文',
    },
    'zh-Hant': {
        'file': 'zh-hant.html', 'html_lang': 'zh-Hant', 'label': '繁體中文', 'brand': '回憶郵票相機',
        'title': '回憶郵票相機 — 把照片變成齒孔郵票與旅行回憶書（iOS）',
        'desc': '支援 iPhone 與 iPad，將照片製成擬真齒孔郵票、1,086 種連票拼貼、透明背景 PNG 與可翻頁回憶集；本機處理無廣告。',
        'eyebrow': 'iPhone 與 iPad 官方應用 · 無廣告 · 本機編輯',
        'h1': '把生活照片，做成齒孔郵票與紙感回憶集。',
        'lead': '拍照或選取相片即可裁切成郵票，自訂標題、日期與地點，排出 1,086 種連票拼貼或裝訂成書。',
        'cta_dl': '前往 App Store 下載', 'cta_guide': '郵票與拼貼說明（EN）', 'cta_priv': '隱私權政策',
        'meta': '僅於 Apple App Store 提供（App ID: 6801863462），不支援 Android。無免費試用，訂閱與永久買斷價格依商店顯示為準。',
        'trust': ['裝置端本機編輯', '免註冊帳號', '無第三方廣告追蹤'],
        'mascot': '回憶郵票相機角色 Postie',
        'feat_eye': '作品與版式', 'feat_h2': '一枚照片郵票，或整冊旅行故事。',
        'feat_sub': '每天可免費儲存 5 枚郵票與 2 本相簿，並可免費預覽所有回憶集裝幀與排版；Pro 解鎖保存新書、全部 1,086 種連票版式與透明 PNG。',
        'cards': [
            ('01 · 照片郵票', '18 種版式與 15 種印刷質感', '免費含 6 種版式與 3 種質感，Pro 解鎖全套 18 種版式與 15 種印刷效果，支援自訂標題、日期與地點。', 'assets/stamp-zh.jpg'),
            ('02 · 連票拼貼', '1,086 種連票版面', '挑選 2–15 張照片組合成齒孔連票海報；每種張數免費含 3 款排版，Pro 開啟全部 1,086 種組合。', 'assets/sheet-life.jpg'),
            ('03 · 回憶集', '12 款實體感裝幀與透明 PNG', '翻頁瀏覽、書本畫廊與散張連票皆支援，Pro 可保存與匯出新版本及透明背景 PNG 貼紙。', 'assets/book-zh.jpg'),
        ],
        'free_h2': '功能邊界說明', 'free_p': '可在 App 內「設定 → 升級方案 / 恢復購買」管理權益或隨時透過 Apple ID 訂閱設定取消。',
        'rows': [
            ('免費體驗', '每日 5 枚郵票、2 本相簿、6 種版式、每組 3 款連票排版及全部回憶集免費預覽', '免費'),
            ('Pro 權限', '18 版式、15 質感、1,086 連票版面、保存/匯出回憶集、透明 PNG 與私人 iCloud 同步', '月付 / 年付 / 永久買斷'),
        ],
        'guides_h2': '延伸閱讀', 'guides': [('Photo Stamps Guide', 'English Guide →', 'photo-stamps.html'), ('Memory Books Guide', 'English Guide →', 'memory-books.html'), ('FAQ & Troubleshooting', 'Open FAQ →', 'faq.html')],
        'sup_title': '需要技術支援或問題回報？',
        'sup_desc': '請前往 GitHub Issues 提交再現步驟與裝置型號，請勿張貼個人照片或收據。',
        'sup_btn1': '查看 FAQ', 'sup_btn2': 'GitHub Issues',
        'nav': [('faq.html', 'FAQ'), ('privacy/en/', 'Privacy')],
        'priv_href': 'privacy/en/', 'priv_label': '隱私權政策',
        'foot': '© 2027 FZelinda · 回憶郵票相機（App ID 6801863462）', 'skip': '跳至主要內容',
    },
    'ja': {
        'file': 'ja.html', 'html_lang': 'ja', 'label': '日本語', 'brand': '思い出切手カメラ',
        'title': '思い出切手カメラ — 写真をリアルな目打ち切手＆思い出帳に（iOS）',
        'desc': 'iPhone・iPadで写真を目打ち付き記念切手に変換。18種の型・15種の印刷風・1,086通りの連刷シート・めくれる思い出帳・透過PNG書き出しに対応。',
        'eyebrow': 'iPhone・iPad 公式アプリ · 広告なし · 端末内処理',
        'h1': '日常の一枚を、目打ち切手とページをめくる思い出帳に。',
        'lead': '写真を切り抜いて紙質感のデジタル切手に。タイトル・日付・場所を添えて、連刷コラージュや本のようなアルバムに綴じられます。',
        'cta_dl': 'App Storeでダウンロード', 'cta_guide': '機能ガイド（EN）', 'cta_priv': 'プライバシーポリシー',
        'meta': 'App Store 専売（ID: 6801863462 / iPhone・iPad専用、Android版はありません）。無料トライアルなし。',
        'trust': ['端末内で完結する画像処理', 'アカウント登録不要', '広告・トラッキングなし'],
        'mascot': 'スタンプスタジオのマスコット Postie',
        'feat_eye': '主な特徴', 'feat_h2': '一枚の記念切手から、一冊の旅アルバムまで。',
        'feat_sub': '1日5枚・アルバム2冊まで無料で作成でき、思い出帳の編集やプレビューも無料でお試しいただけます。',
        'cards': [
            ('01 · 記念切手', '18種の型と15種の印刷風', '無料6種・Pro12種のレイアウトと質感から選び、タイトル・日付・場所を自由にレイアウト。', 'assets/stamp-en.jpg'),
            ('02 · 連刷シート', '2〜15枚対応の1,086通り', 'つなぎ目ごとリアルに表現。各枚数3種類まで無料、Proで全1,086レイアウトを解放。', 'assets/sheet-life.jpg'),
            ('03 · 思い出帳＆透過PNG', '12種の製本と透過PNG書き出し', 'ページめくりやギャラリー表示に加え、Proでは新規保存・書き出し・透過PNGステッカー保存やiCloud同期に対応。', 'assets/book-en.jpg'),
        ],
        'free_h2': '無料プランと Pro プラン', 'free_p': '月額・年額サブスクリプションおよび買い切りプランを提供しています（無料トライアルなし）。',
        'rows': [
            ('無料枠', '1日5枚まで保存・2冊のアルバム・基本型6種・連刷各3種・思い出帳プレビュー', '無料'),
            ('Memory Camera Pro', '無制限保存・全18型・15印刷風・全1,086連刷・本の保存/書き出し・透過PNG・iCloud同期', '月額 / 年額 / 買い切り'),
        ],
        'guides_h2': 'ガイド・FAQ', 'guides': [('Photo Stamps Guide', '英語ガイド →', 'photo-stamps.html'), ('Memory Books Guide', '英語ガイド →', 'memory-books.html'), ('FAQ & Troubleshooting', 'よくある質問（EN） →', 'faq.html')],
        'sup_title': '購入の復元・アクセス権・同期でお困りですか？',
        'sup_desc': 'アプリ内の「設定 → Pro」から購入を復元できます。不具合の報告は GitHub Issues へお寄せください（写真や領収書は投稿しないでください）。',
        'sup_btn1': 'FAQを見る', 'sup_btn2': 'GitHub Issues',
        'nav': [('photo-stamps.html', 'Photo Stamps'), ('memory-books.html', 'Memory Books'), ('faq.html', 'FAQ'), ('privacy/en/', 'プライバシー')],
        'priv_href': 'privacy/en/', 'priv_label': 'プライバシーポリシー',
        'foot': '© 2027 FZelinda · 思い出切手カメラ（App ID 6801863462）', 'skip': '本文へスキップ',
    },
    'ko': {
        'file': 'ko.html', 'html_lang': 'ko', 'label': '한국어', 'brand': '추억 우표 카메라',
        'title': '추억 우표 카메라 — 사진을 기념 우표와 추억 포토북으로 (iOS)',
        'desc': 'iPhone과 iPad에서 사진을 천공 우표, 1,086종 연표 시트, 투명 PNG 스티커 및 책처럼 넘기는 추억집으로 만들어 보세요. 기기 내 처리, 광고 없음.',
        'eyebrow': 'iPhone · iPad 공식 앱 · 광고 없음 · 기기 내 처리',
        'h1': '일상의 사진을 천공 우표와 추억 포토북으로 간직하세요.',
        'lead': '사진을 찍거나 골라 종이 질감과 톱니 테두리가 살아 있는 우표로 만들고, 제목·날짜·장소를 더해 한 권의 책으로 엮어 보세요.',
        'cta_dl': 'App Store에서 다운로드', 'cta_guide': '가이드 보기 (EN)', 'cta_priv': '개인정보 처리방침',
        'meta': 'Apple App Store 전용 (App ID: 6801863462, Android 버전 없음). 무료 체험 기간은 제공되지 않습니다.',
        'trust': ['기기 내 사진 편집', '계정 로그인 불필요', '광고 및 타 앱 추적 없음'],
        'mascot': '스튜디오 캐릭터 Postie',
        'feat_eye': '핵심 기능', 'feat_h2': '한 장의 우표에서 한 권의 여행 포토북까지.',
        'feat_sub': '하루 5장 저장 및 앨범 2개까지 무료이며, 모든 제본과 추억집 편집 미리보기를 무료로 살펴볼 수 있습니다.',
        'cards': [
            ('01 · 사진 우표', '18가지 레이아웃 · 15가지 인쇄 색감', '무료 6종/Pro 12종 우표 틀과 인쇄 색감, 선택형 제목·날짜·장소 캡션 지원.', 'assets/stamp-en.jpg'),
            ('02 · 연표 시트', '2~15장 1,086종 시트 콜라주', '장수별 무료 3종 제공, Pro 업그레이드 시 1,086가지 연결 우표 시트 모두 사용 가능.', 'assets/sheet-life.jpg'),
            ('03 · 추억집 & 투명 PNG', '12가지 제본과 투명 PNG 내보내기', '페이지 넘김과 표지 갤러리 지원. Pro에서 새 책 저장/내보내기, 투명 PNG 및 iCloud 동기화 제공.', 'assets/book-en.jpg'),
        ],
        'free_h2': '무료 vs Pro 구성', 'free_p': '월간·연간 자동 갱신 구독 및 평생 소장(일회성) 옵션을 제공합니다.',
        'rows': [
            ('무료 기능', '일 5장 저장, 앨범 2개, 기본 틀 6종, 장수별 시트 3종, 추억집 무료 편집 미리보기', '무료'),
            ('Pro 멤버십', '무제한 저장, 18종 틀·15종 색감, 1,086종 시트, 책 저장/내보내기, 투명 PNG, iCloud 동기화', '월간 / 연간 / 평생 소장'),
        ],
        'guides_h2': '상세 가이드 및 도움말', 'guides': [('Photo Stamps Guide', '영어 가이드 →', 'photo-stamps.html'), ('Memory Books Guide', '영어 가이드 →', 'memory-books.html'), ('FAQ & Troubleshooting', '자주 묻는 질문(EN) →', 'faq.html')],
        'sup_title': '구매 복원이나 동기화에 도움이 필요하신가요?',
        'sup_desc': '앱 내 설정 → Pro에서 구매 복원을 누르거나, 재현 단계를 GitHub Issues에 남겨 주세요(개인 사진이나 영수증 첨부 금지).',
        'sup_btn1': 'FAQ 보기', 'sup_btn2': 'GitHub Issues',
        'nav': [('photo-stamps.html', 'Photo Stamps'), ('memory-books.html', 'Memory Books'), ('faq.html', 'FAQ'), ('privacy/en/', '개인정보')],
        'priv_href': 'privacy/en/', 'priv_label': '개인정보 처리방침',
        'foot': '© 2027 FZelinda · 추억 우표 카메라 (App ID 6801863462)', 'skip': '본문으로 건너뛰기',
    },
    'de': {
        'file': 'de.html', 'html_lang': 'de', 'label': 'Deutsch', 'brand': 'Fotomarken-Kamera',
        'title': 'Fotomarken-Kamera — Fotos als Fotomarken & Erinnerungsbuch (iOS)',
        'desc': 'Verwandle iPhone- & iPad-Fotos in echte Fotomarken mit Zähnung, 1.086 Bögen, transparenten PNGs und blätterbaren Erinnerungsbüchern. Komplett lokal.',
        'eyebrow': 'OFFIZIELLE iOS & iPadOS APP · KEINE WERBUNG',
        'h1': 'Aus deinen Fotos werden echte Marken &amp; Erinnerungsbücher.',
        'lead': 'Wähle Fotos aus, gestalte Fotomarken mit Zähnung, Drucklook, Titel, Datum und Ort und binde sie in 12 Einbände oder 1.086 Bögen.',
        'cta_dl': 'Im App Store laden', 'cta_guide': 'Guide lesen (EN)', 'cta_priv': 'Datenschutz',
        'meta': 'Nur für iPhone und iPad im Apple App Store (ID: 6801863462). Kein Android/APK. Kein kostenloser Probezeitraum.',
        'trust': ['Verarbeitung auf dem Gerät', 'Ohne Konto-Anmeldung', 'Keine Werbung oder Tracking'],
        'mascot': 'Postie, Studio-Maskottchen',
        'feat_eye': 'FUNKTIONEN', 'feat_h2': 'Von einer Marke bis zum ganzen Reisebuch.',
        'feat_sub': 'Bis zu 5 gespeicherte Marken pro Tag und 2 Alben kostenlos; jede Buchbindung lässt sich vorab frei ausprobieren.',
        'cards': [
            ('01 · FOTOMARKEN', '18 Vorlagen & 15 Drucklooks', '6 Vorlagen und 3 Drucklooks kostenlos, alle 18 Vorlagen und 15 Looks mit Pro.', 'assets/stamp-en.jpg'),
            ('02 · BÖGEN', '1.086 verbundene Marken-Bögen', '2 bis 15 Fotos nahtlos als Bogen: 3 kostenlose Layouts je Anzahl, 1.086 mit Pro.', 'assets/sheet-life.jpg'),
            ('03 · BÜCHER & PNG', '12 Buchbindungen & transparentes PNG', 'Blätterbare Erinnerungsbücher mit 15 Papierthemen sowie Pro-Export als transparentes PNG und iCloud-Sync.', 'assets/book-en.jpg'),
        ],
        'free_h2': 'Kostenlos vs. Pro', 'free_p': 'Monats-, Jahresabo oder Einmalkauf über Apple StoreKit.',
        'rows': [
            ('Kostenlos', '5 Marken/Tag, 2 Alben, 6 Vorlagen, 3 Bögen je Fotomenge, freie Buchvorschau', '0 €'),
            ('Pro', 'Unbegrenzt, 18 Vorlagen, 15 Drucklooks, 1.086 Bögen, Buchspeicherung, transparentes PNG & iCloud', 'Monatlich / Jährlich / Einmalig'),
        ],
        'guides_h2': 'Hilfe & Richtlinien', 'guides': [('Photo Stamps Guide', 'Englischer Guide →', 'photo-stamps.html'), ('Memory Books Guide', 'Englischer Guide →', 'memory-books.html'), ('FAQ & Support', 'FAQ öffnen →', 'faq.html')],
        'sup_title': 'Fragen zu Käufen, Rechten oder iCloud?',
        'sup_desc': 'Nutze Einstellungen → Pro → Käufe wiederherstellen in der App oder melde Fehler über GitHub Issues ohne private Fotos.',
        'sup_btn1': 'FAQ ansehen', 'sup_btn2': 'GitHub Issues',
        'nav': [('faq.html', 'FAQ'), ('privacy/en/', 'Datenschutz')],
        'priv_href': 'privacy/en/', 'priv_label': 'Datenschutz',
        'foot': '© 2027 FZelinda · Fotomarken-Kamera (App ID 6801863462)', 'skip': 'Zum Inhalt springen',
    },
    'fr': {
        'file': 'fr.html', 'html_lang': 'fr', 'label': 'Français', 'brand': 'Caméra Timbre',
        'title': 'Caméra Timbre — Transformez vos photos en timbres et livres (iOS)',
        'desc': 'Créez des timbres photo dentelés, 1 086 planches, des PNG transparents et des livres souvenirs sur iPhone et iPad. Retouche locale sans publicité.',
        'eyebrow': 'APPLICATION OFFICIELLE iOS & iPadOS · SANS PUB',
        'h1': 'Vos photos du quotidien en timbres et livres souvenirs.',
        'lead': 'Choisissez vos photos, ajoutez dentelure, grain d’impression, titre, date et lieu, puis composez des planches ou des livres à feuilleter.',
        'cta_dl': 'Télécharger dans l’App Store', 'cta_guide': 'Guide (EN)', 'cta_priv': 'Confidentialité',
        'meta': 'Exclusif App Store iOS/iPadOS (ID : 6801863462). Aucune version Android. Sans essai gratuit.',
        'trust': ['Traitement sur l’appareil', 'Sans création de compte', 'Zéro publicité ni suivi'],
        'mascot': 'Postie, compagnon du studio',
        'feat_eye': 'APERÇU', 'feat_h2': 'D’un timbre unique à tout un carnet de voyage.',
        'feat_sub': '5 timbres/jour et 2 albums gratuits ; aperçu gratuit de tous les livres et reliures.',
        'cards': [
            ('01 · TIMBRES', '18 modèles et 15 rendus', '6 modèles et 3 rendus gratuits ; l’ensemble complet de 18 modèles et 15 rendus avec Pro.', 'assets/stamp-en.jpg'),
            ('02 · PLANCHES', '1 086 planches connectées', 'Combinez 2 à 15 photos sur une planche dentelée : 3 mises en page gratuites par nombre, 1 086 avec Pro.', 'assets/sheet-life.jpg'),
            ('03 · LIVRES & PNG', '12 reliures et export PNG transparent', 'Livres à feuilleter et export autocollant PNG transparent ou synchro iCloud privée avec Pro.', 'assets/book-en.jpg'),
        ],
        'free_h2': 'Gratuit vs Pro', 'free_p': 'Abonnement mensuel, annuel ou achat à vie gérés via Apple.',
        'rows': [
            ('Gratuit', '5 timbres/jour, 2 albums, 6 modèles, 3 planches par quantité, aperçu libre des livres', 'Gratuit'),
            ('Pro', 'Illimité, 18 modèles, 15 rendus, 1 086 planches, sauvegarde/export de livres, PNG transparent, iCloud', 'Mensuel / Annuel / À vie'),
        ],
        'guides_h2': 'Guides et aide', 'guides': [('Guide Timbres (EN)', 'Lire →', 'photo-stamps.html'), ('Guide Livres (EN)', 'Lire →', 'memory-books.html'), ('FAQ & Support', 'Ouvrir la FAQ →', 'faq.html')],
        'sup_title': 'Besoin d’aide pour restaurer un achat ou iCloud ?',
        'sup_desc': 'Utilisez Réglages → Pro → Restaurer les achats ou ouvrez un ticket public sur GitHub Issues sans photos privées.',
        'sup_btn1': 'Voir la FAQ', 'sup_btn2': 'GitHub Issues',
        'nav': [('faq.html', 'FAQ'), ('privacy/en/', 'Confidentialité')],
        'priv_href': 'privacy/en/', 'priv_label': 'Confidentialité',
        'foot': '© 2027 FZelinda · Caméra Timbre (App ID 6801863462)', 'skip': 'Aller au contenu',
    },
    'es': {
        'file': 'es.html', 'html_lang': 'es', 'label': 'Español', 'brand': 'Cámara Sello',
        'title': 'Cámara Sello — Convierte fotos en sellos y libros de recuerdos (iOS)',
        'desc': 'Crea sellos perforados, 1.086 hojas conectadas, PNG transparentes y libros de recuerdos para hojear en iPhone y iPad. Edición local sin anuncios.',
        'eyebrow': 'APP OFICIAL PARA iOS Y iPadOS · SIN ANUNCIOS',
        'h1': 'Convierte tus fotos en sellos y libros de recuerdos.',
        'lead': 'Elige fotos, añade bordes dentados, acabados impresos, título, fecha y lugar, y organízalas en hojas conectadas o libros para hojear.',
        'cta_dl': 'Descargar en App Store', 'cta_guide': 'Guía (EN)', 'cta_priv': 'Privacidad',
        'meta': 'Solo en Apple App Store (ID: 6801863462). No hay versión Android ni APK. Sin periodo de prueba gratuito.',
        'trust': ['Edición en tu dispositivo', 'Sin registro de cuenta', 'Sin anuncios ni rastreo'],
        'mascot': 'Postie, compañero del estudio',
        'feat_eye': 'FUNCIONES', 'feat_h2': 'De un sello suelto a un libro de viaje completo.',
        'feat_sub': '5 sellos gratis al día y 2 álbumes gratuitos; vista previa gratuita de todos los libros.',
        'cards': [
            ('01 · SELLOS', '18 diseños y 15 acabados', '6 diseños y 3 acabados gratis; los 18 diseños y 15 acabados con Pro.', 'assets/stamp-en.jpg'),
            ('02 · HOJAS', '1.086 hojas conectadas', 'Combina de 2 a 15 fotos en una hoja continua: 3 composiciones gratis por cantidad y 1.086 con Pro.', 'assets/sheet-life.jpg'),
            ('03 · LIBROS Y PNG', '12 encuadernaciones y PNG transparente', 'Libros para hojear, 15 temas de papel y exportación PNG transparente o iCloud privado con Pro.', 'assets/book-en.jpg'),
        ],
        'free_h2': 'Gratis vs. Pro', 'free_p': 'Suscripción mensual, anual o compra única vitalicia en App Store.',
        'rows': [
            ('Gratis', '5 sellos/día, 2 álbumes, 6 diseños, 3 hojas por cantidad, vista previa de libros', 'Gratis'),
            ('Pro', 'Ilimitado, 18 diseños, 15 acabados, 1.086 hojas, guardar/exportar libros, PNG transparente e iCloud', 'Mensual / Anual / Vitalicio'),
        ],
        'guides_h2': 'Guías y ayuda', 'guides': [('Guía de Sellos (EN)', 'Leer →', 'photo-stamps.html'), ('Guía de Libros (EN)', 'Leer →', 'memory-books.html'), ('FAQ y Soporte', 'Abrir FAQ →', 'faq.html')],
        'sup_title': '¿Necesitas ayuda con compras o iCloud?',
        'sup_desc': 'Abre Ajustes → Pro → Restaurar compras en la app o informa incidencias en GitHub Issues sin fotos ni recibos privados.',
        'sup_btn1': 'Ver FAQ', 'sup_btn2': 'GitHub Issues',
        'nav': [('faq.html', 'FAQ'), ('privacy/en/', 'Privacidad')],
        'priv_href': 'privacy/en/', 'priv_label': 'Privacidad',
        'foot': '© 2027 FZelinda · Cámara Sello (App ID 6801863462)', 'skip': 'Saltar al contenido',
    },
}


def build_homes():
    for code, data in HOME_COPY.items():
        fname = data['file']
        lang_links = [(lc, lbl, lf, lc == code) for lc, lbl, lf in LANG_HOMES]
        nav_items = [(h, l, False) for h, l in data['nav']]
        cards_html = ''.join(
            f'<article class="card"><span class="num">{num}</span><h3>{title}</h3><p>{desc}</p>'
            f'<img class="preview" src="{img}" alt="{title}" loading="lazy"></article>'
            for num, title, desc, img in data['cards']
        )
        rows_html = ''.join(f'<tr><th>{a}</th><td>{b}</td><td>{c}</td></tr>' for a, b, c in data['rows'])
        guides_html = ''.join(
            f'<a class="card-link" href="{href}"><b>{gt}</b><span>{gs}</span></a>'
            for gt, gs, href in data['guides']
        )
        trust_html = ''.join(f'<span><i></i>{t}</span>' for t in data['trust'])
        screen_home = 'assets/screen-home-zh.jpg' if code.startswith('zh') else 'assets/screen-home-en.jpg'
        screen_gal = 'assets/screen-gallery-zh.jpg' if code.startswith('zh') else 'assets/screen-gallery-en.jpg'

        body = f"""
<div class="wrap">
  <section class="hero">
    <div>
      <div class="eyebrow">{data['eyebrow']}</div>
      <h1>{data['h1']}</h1>
      <p class="lead">{data['lead']}</p>
      <div class="actions">
        <a class="button primary" href="{STORE_HERO}">{data['cta_dl']}</a>
        <a class="button secondary" href="{data['guides'][0][2]}">{data['cta_guide']}</a>
        <a class="button secondary" href="{data['priv_href']}">{data['cta_priv']}</a>
      </div>
      <div class="trust-row">{trust_html}</div>
      <p class="meta-note">{data['meta']}</p>
    </div>
    <div class="hero-showcase">
      <img class="main-art" src="{data['cards'][0][3]}" alt="{data['cards'][0][1]}">
      <div class="sub-art">
        <img src="{screen_home}" alt="{data['brand']} iPhone UI">
        <div class="mascot-badge"><img src="assets/postie.png" alt="Postie"><span>{data['mascot']}</span></div>
      </div>
    </div>
  </section>

  <section class="section">
    <div class="section-head">
      <div><div class="eyebrow">{data['feat_eye']}</div><h2>{data['feat_h2']}</h2></div>
      <p>{data['feat_sub']}</p>
    </div>
    <div class="grid-3">{cards_html}</div>
    <div class="gallery-strip">
      <figure><img src="{screen_home}" alt="Home screen" loading="lazy"><figcaption>Home · Stamp Showcase</figcaption></figure>
      <figure><img src="assets/sheet-landmark.jpg" alt="Connected landmark sheet" loading="lazy"><figcaption>Connected Sheet</figcaption></figure>
      <figure><img src="{screen_gal}" alt="Cover gallery" loading="lazy"><figcaption>Cover Gallery</figcaption></figure>
      <figure><div class="checker"><img src="assets/stamp-transparent.png" alt="Transparent PNG cutout" loading="lazy"></div><figcaption>Transparent PNG Cutout</figcaption></figure>
    </div>
  </section>

  <section class="section">
    <h2>{data['free_h2']}</h2>
    <p>{data['free_p']}</p>
    <div class="table-wrap"><table><thead><tr><th>Tier / Feature</th><th>Free</th><th>Memory Camera Pro</th></tr></thead><tbody>{rows_html}</tbody></table></div>
  </section>

  <section class="section" id="support">
    <h2>{data['guides_h2']}</h2>
    <div class="guide-links">{guides_html}</div>
    <div class="supportbox">
      <div><strong>{data['sup_title']}</strong><p>{data['sup_desc']}</p></div>
      <div class="contact-actions">
        <a href="{data['guides'][-1][2]}">{data['sup_btn1']}</a>
        <a class="quiet" href="{ISSUES_NEW}">{data['sup_btn2']}</a>
      </div>
    </div>
  </section>
</div>"""

        render_shell(
            rel_file=fname,
            html_lang=data['html_lang'],
            title=data['title'],
            description=data['desc'],
            hreflang_html=HOME_HREFLANGS,
            schemas=[software_jsonld(url_for(fname), data['brand'], data['desc'], data['html_lang'], STORE_HERO)],
            brand_name=data['brand'],
            brand_href=fname,
            nav_items=nav_items,
            current_lang_label=data['label'],
            lang_links=lang_links,
            body_html=body,
            footer_left=data['foot'],
            footer_links=[
                (STORE_HERO, 'App Store'),
                (data['priv_href'], data['priv_label']),
                (EULA_URL, 'Apple Terms'),
                (ISSUES_URL, 'GitHub Issues'),
            ],
            skip_label=data['skip'],
        )


def guide_hreflangs(en_file: str, zh_file: str) -> str:
    return (
        f'<link rel="alternate" hreflang="en" href="{url_for(en_file)}">'
        f'<link rel="alternate" hreflang="zh-Hans" href="{url_for(zh_file)}">'
        f'<link rel="alternate" hreflang="x-default" href="{url_for(en_file)}">'
    )


def breadcrumb_schema(items: list[tuple[str, str]]) -> dict:
    return {
        '@context': 'https://schema.org',
        '@type': 'BreadcrumbList',
        'itemListElement': [{'@type': 'ListItem', 'position': idx + 1, 'name': name, 'item': url} for idx, (name, url) in enumerate(items)],
    }


def build_guides_and_faqs():
    ps_hl = guide_hreflangs('photo-stamps.html', 'zh-photo-stamps.html')
    en_ps_body = f"""
<article class="article">
  <div class="breadcrumb"><a href="index.html">Memory Camera</a> / Photo Stamps &amp; Connected Sheets</div>
  <div class="eyebrow">HOW MEMORY CAMERA WORKS</div>
  <h1>Turn Photos into Perforated Stamps &amp; 1,086 Connected Collage Sheets</h1>
  <p class="summary">Memory Camera (App Store ID 6801863462) turns iPhone and iPad photos into perforated keepsake stamps with tactile paper edges, print tones, captions, and seamless multi-photo sheets—all processed locally on device.</p>
  <h2>18 Stamp Formats &amp; 15 Print Looks</h2>
  <p>Select up to 15 photos in a batch or shoot a photo in-app. Adjust subject-safe framing across 18 stamp templates (6 free, 12 unlocked with Pro) spanning portrait, square, landscape, and wide layouts. Apply 15 print looks (3 free, 12 with Pro), optional postmarks, and customizable paper themes.</p>
  <img src="assets/stamp-en.jpg" alt="Perforated photo stamp sample" style="max-width:420px;border-radius:14px;margin:20px 0;">
  <h2>Optional Title, Date, and Place Captions</h2>
  <p>Every photo supports an optional title, shooting date, and city/place caption. Blank titles automatically collapse extra bottom space so your photo fills the stamp naturally.</p>
  <h2>1,086 Connected Collage Sheets (2 to 15 Photos)</h2>
  <p>Open a saved album or select multiple stamps to arrange connected perforated stamp sheets. Memory Camera generates 1,086 distinct connected-sheet layouts for 2–15 photos—3 free layouts per photo count, with the full library available in Memory Camera Pro.</p>
  <img src="assets/sheet-life.jpg" alt="Connected stamp sheet" style="max-width:460px;border-radius:14px;margin:20px 0;">
  <h2>Transparent PNG Sticker Export</h2>
  <p>Pro members can export any individual stamp with a true transparent background (alpha PNG) for digital journals, slide decks, or messaging stickers.</p>
  <div class="actions"><a class="button primary" href="{STORE_GUIDE}">Get Memory Camera on iOS</a><a class="button secondary" href="memory-books.html">Next: Memory Books Guide</a></div>
</article>"""
    render_shell(
        rel_file='photo-stamps.html', html_lang='en',
        title='How to Turn Photos into Perforated Stamps on iPhone — Memory Camera',
        description='Guide to making perforated photo stamps, customizing 18 stamp templates, 15 print looks, and 1,086 connected collage sheets on iPhone and iPad.',
        hreflang_html=ps_hl,
        schemas=[breadcrumb_schema([('Home', BASE), ('Photo Stamps Guide', url_for('photo-stamps.html'))]), software_jsonld(url_for('photo-stamps.html'), 'Memory Camera', 'Perforated photo stamps and connected collage sheets on iPhone.', 'en', STORE_GUIDE)],
        brand_name='Memory Camera', brand_href='index.html',
        nav_items=[('photo-stamps.html', 'Photo Stamps', True), ('memory-books.html', 'Memory Books', False), ('faq.html', 'FAQ', False), ('privacy/en/', 'Privacy', False)],
        current_lang_label='English',
        lang_links=[('en', 'English', 'photo-stamps.html', True), ('zh-Hans', '简体中文', 'zh-photo-stamps.html', False)],
        body_html=en_ps_body,
        footer_left='© 2027 FZelinda · Memory Camera',
        footer_links=[(STORE_GUIDE, 'App Store'), ('index.html', 'Home'), ('privacy/en/', 'Privacy Policy'), (ISSUES_URL, 'GitHub Issues')],
    )

    zh_ps_body = f"""
<article class="article">
  <div class="breadcrumb"><a href="zh-hans.html">回忆邮票相机</a> / 照片变邮票与连票指南</div>
  <div class="eyebrow">功能详述</div>
  <h1>把 iPhone 照片变成拟真齿孔邮票与 1,086 种连票拼贴</h1>
  <p class="summary">回忆邮票相机（App Store ID: 6801863462）支持在设备本地把日常照片制作成真实纸边齿孔邮票、加标题日期地点、导出透明 PNG，并生成 2–15 张照片的无缝连票拼贴。</p>
  <h2>18 种邮票版式与 15 种印刷质感</h2>
  <p>单次最多可批量处理 15 张照片。提供 18 种版式（免费 6 种 / Pro 12 种），涵盖竖构图、方形、横幅与宽画幅；15 种印刷风格（免费 3 种 / Pro 12 种）呈现不同纸感与色温；支持标题、拍摄日期与城市地点可选标注，留空时自动不留多余白边。</p>
  <img src="assets/stamp-zh.jpg" alt="齿孔邮票示例" style="max-width:420px;border-radius:14px;margin:20px 0;">
  <h2>2–15 枚照片 · 1,086 种连票排版</h2>
  <p>从已保存邮票中多选 2 至 15 枚照片，或打开回忆集散张连票模式，系统可生成共 1,086 种无缝连票版面。每个照片数量默认开放 3 款实用版式，Pro 解锁全部 1,086 种拼贴拓扑。</p>
  <img src="assets/sheet-life.jpg" alt="四连票拼贴成品" style="max-width:460px;border-radius:14px;margin:20px 0;">
  <h2>透明背景 PNG 贴纸与本地保护</h2>
  <p>所有照片裁剪与调色均在 iPhone / iPad 本地完成，不上传服务器。升级 Pro 后可将单枚邮票导出为真实透明背景的 PNG 贴纸，贴进手账 App 或聊天分享。</p>
  <div class="actions"><a class="button primary" href="{STORE_GUIDE}">前往 App Store 下载</a><a class="button secondary" href="zh-memory-books.html">继续阅读：回忆集与装帧指南</a></div>
</article>"""
    render_shell(
        rel_file='zh-photo-stamps.html', html_lang='zh-CN',
        title='把照片变成齿孔邮票与 1086 种连票拼贴 — 回忆邮票相机官方指南',
        description='详解回忆邮票相机的 18 种邮票版式、15 种印刷质感、1086 种连票排版与透明背景 PNG 导出说明。',
        hreflang_html=ps_hl,
        schemas=[breadcrumb_schema([('首页', url_for('zh-hans.html')), ('邮票与连票指南', url_for('zh-photo-stamps.html'))]), software_jsonld(url_for('zh-photo-stamps.html'), '回忆邮票相机', '照片变齿孔邮票与 1086 种连票拼贴 iOS 应用。', 'zh-Hans', STORE_GUIDE)],
        brand_name='回忆邮票相机', brand_href='zh-hans.html',
        nav_items=[('zh-photo-stamps.html', '邮票与连票', True), ('zh-memory-books.html', '回忆集', False), ('zh-faq.html', '常见问题', False), ('privacy/zh-hans/', '隐私政策', False)],
        current_lang_label='简体中文',
        lang_links=[('zh-Hans', '简体中文', 'zh-photo-stamps.html', True), ('en', 'English', 'photo-stamps.html', False)],
        body_html=zh_ps_body,
        footer_left='© 2027 FZelinda · 回忆邮票相机',
        footer_links=[(STORE_GUIDE, 'App Store'), ('zh-hans.html', '中文主页'), ('privacy/zh-hans/', '隐私政策'), (ISSUES_URL, 'GitHub Issues')],
        skip_label='跳到正文',
    )

    mb_hl = guide_hreflangs('memory-books.html', 'zh-memory-books.html')
    en_mb_body = f"""
<article class="article">
  <div class="breadcrumb"><a href="index.html">Memory Camera</a> / Memory Books</div>
  <div class="eyebrow">KEEP &amp; REVISIT</div>
  <h1>Page-Turning Memory Books, 12 Bindings &amp; Cover Gallery</h1>
  <p class="summary">Bind favorite travel photos and everyday moments into a digital Memory Book that opens and flips like real stationery—with horizontal book browsing, a cover gallery, and full customization of words, photos, and layouts.</p>
  <h2>12 Binding Editions + Loose Sheet Mode</h2>
  <p>Pick from 12 physical-inspired bindings (including ivory storybooks, museum folios, concertina folds, and dark nocturnal archives) or switch to Loose Sheet mode to export connected stamp sheets. Pair any book with 15 paper color themes.</p>
  <img src="assets/book-en.jpg" alt="Memory Book spread" style="max-width:480px;border-radius:14px;margin:20px 0;">
  <h2>Free Preview vs. Pro Save &amp; Export</h2>
  <p>Every user can build, reorder photos, edit captions, switch bindings, and preview full page turns inside Memory Books for free. Memory Camera Pro lets you save new books, save changes, and export new versions—while any already-saved original book stays readable and shareable even if a subscription ends.</p>
  <div class="actions"><a class="button primary" href="{STORE_GUIDE}">Download Memory Camera</a><a class="button secondary" href="faq.html">Read FAQ &amp; Pricing</a></div>
</article>"""
    render_shell(
        rel_file='memory-books.html', html_lang='en',
        title='Memory Books & Travel Scrapbook Guide — Memory Camera (iOS)',
        description='Learn how Memory Books work in Memory Camera: 12 physical bindings, 15 paper themes, loose connected sheets, and free preview vs Pro saving.',
        hreflang_html=mb_hl,
        schemas=[breadcrumb_schema([('Home', BASE), ('Memory Books Guide', url_for('memory-books.html'))])],
        brand_name='Memory Camera', brand_href='index.html',
        nav_items=[('photo-stamps.html', 'Photo Stamps', False), ('memory-books.html', 'Memory Books', True), ('faq.html', 'FAQ', False), ('privacy/en/', 'Privacy', False)],
        current_lang_label='English',
        lang_links=[('en', 'English', 'memory-books.html', True), ('zh-Hans', '简体中文', 'zh-memory-books.html', False)],
        body_html=en_mb_body,
        footer_left='© 2027 FZelinda · Memory Camera',
        footer_links=[(STORE_GUIDE, 'App Store'), ('index.html', 'Home'), ('privacy/en/', 'Privacy Policy'), (ISSUES_URL, 'GitHub Issues')],
    )

    zh_mb_body = f"""
<article class="article">
  <div class="breadcrumb"><a href="zh-hans.html">回忆邮票相机</a> / 回忆集指南</div>
  <div class="eyebrow">装订与翻阅</div>
  <h1>可翻页旅行回忆集：12 种纸感装帧与画廊概览</h1>
  <p class="summary">把零散照片装订成私人回忆书：支持书册横向翻阅与画廊总览，自由编辑图文标题、日期与书页排版，并可在散张连票与 12 种书册装帧间无缝切换。</p>
  <h2>12 种实体感装帧与 15 种纸张配色</h2>
  <p>涵盖山海叙事册、棉纸折页、博物馆图录、深色暗夜档案册等 12 种书册装帧，以及散张连票模式。书名、副标题、页脚附言、字号、字体风格和每页版式都可以按页面独立调整。</p>
  <img src="assets/book-zh.jpg" alt="回忆集翻开双页" style="max-width:480px;border-radius:14px;margin:20px 0;">
  <h2>免费预览与 Pro 保存边界</h2>
  <p>所有用户都可以免费在回忆集中换装帧、改字词、调顺序与预览翻书效果。保存新建的回忆集、保存对已存书册的修改以及导出新版本需要 Pro；即使未来不再续订，此前已保存的原件依然可以继续打开阅读和分享。</p>
  <div class="actions"><a class="button primary" href="{STORE_GUIDE}">前往 App Store 下载</a><a class="button secondary" href="zh-faq.html">查看常见问题</a></div>
</article>"""
    render_shell(
        rel_file='zh-memory-books.html', html_lang='zh-CN',
        title='旅行回忆集与 12 种装帧画廊 — 回忆邮票相机官方指南',
        description='介绍回忆邮票相机的回忆集功能：书册翻阅、画廊总览、12 种装帧、散张连票及免费预览与 Pro 权限说明。',
        hreflang_html=mb_hl,
        schemas=[breadcrumb_schema([('首页', url_for('zh-hans.html')), ('回忆集指南', url_for('zh-memory-books.html'))])],
        brand_name='回忆邮票相机', brand_href='zh-hans.html',
        nav_items=[('zh-photo-stamps.html', '邮票与连票', False), ('zh-memory-books.html', '回忆集', True), ('zh-faq.html', '常见问题', False), ('privacy/zh-hans/', '隐私政策', False)],
        current_lang_label='简体中文',
        lang_links=[('zh-Hans', '简体中文', 'zh-memory-books.html', True), ('en', 'English', 'memory-books.html', False)],
        body_html=zh_mb_body,
        footer_left='© 2027 FZelinda · 回忆邮票相机',
        footer_links=[(STORE_GUIDE, 'App Store'), ('zh-hans.html', '中文主页'), ('privacy/zh-hans/', '隐私政策'), (ISSUES_URL, 'GitHub Issues')],
        skip_label='跳到正文',
    )

    faq_hl = guide_hreflangs('faq.html', 'zh-faq.html')
    en_qas = [
        ('What can I use for free in Memory Camera?', 'You can create and save up to 5 photo stamps per day across 2 albums, use 6 stamp layouts, 3 print looks, and 3 connected-sheet layouts per photo count, plus create and preview all Memory Books with any binding for free.'),
        ('Does Memory Camera offer a free trial for Pro?', 'No. Memory Camera does not run a free trial; instead, the core stamp maker, connected-sheet preview, and Memory Book editor can be explored without paying upfront.'),
        ('How much does Memory Camera Pro cost?', 'In the US App Store, Memory Camera Pro is offered at $2.99/month, $14.99/year, or a $29.99 one-time Lifetime purchase (prices vary by region and appear on the paywall before confirmation).'),
        ('Can I export stamps as transparent PNG stickers?', 'Yes. Single saved stamps can be exported with a transparent background (alpha PNG) from Stamp Details when unlocked with Memory Camera Pro.'),
        ('Is Memory Camera available on Android or Windows?', 'No. Memory Camera (App ID 6801863462) is exclusively built for Apple iPhone and iPad on the Apple App Store. There is no Android APK or web editor.'),
        ('Are my photos uploaded to external servers or used for AI?', 'No. Photo editing runs locally on your iPhone or iPad, the app has no ads or cross-app tracking, and photos are never used to train generative AI. Optional private iCloud sync uses your personal Apple CloudKit storage.'),
        ('How do I restore purchases or fix camera/iCloud issues?', 'Open Settings → Pro and tap Restore Purchases while signed into the Apple Account used to buy Pro. Camera and Photos permissions are managed in iOS Settings → Privacy & Security. Report bugs without private receipts at GitHub Issues.'),
    ]
    en_faq_schema = {
        '@context': 'https://schema.org',
        '@type': 'FAQPage',
        'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in en_qas],
    }
    en_faq_html = ''.join(f'<details class="item" open><summary>{q}</summary><p>{a}</p></details>' for q, a in en_qas)
    render_shell(
        rel_file='faq.html', html_lang='en',
        title='Memory Camera FAQ — Free Limits, Transparent PNG, Privacy & Troubleshooting',
        description='Answers to frequent questions about Memory Camera on iOS: free stamp quota, 1,086 connected layouts, transparent PNG export, Pro pricing, and iCloud sync.',
        hreflang_html=faq_hl,
        schemas=[en_faq_schema, breadcrumb_schema([('Home', BASE), ('FAQ', url_for('faq.html'))])],
        brand_name='Memory Camera', brand_href='index.html',
        nav_items=[('photo-stamps.html', 'Photo Stamps', False), ('memory-books.html', 'Memory Books', False), ('faq.html', 'FAQ', True), ('privacy/en/', 'Privacy', False)],
        current_lang_label='English',
        lang_links=[('en', 'English', 'faq.html', True), ('zh-Hans', '简体中文', 'zh-faq.html', False)],
        body_html=f'<article class="article"><div class="breadcrumb"><a href="index.html">Memory Camera</a> / FAQ &amp; Support</div><h1>Frequently Asked Questions</h1><p class="summary">Clear answers on what works free, what Pro unlocks, on-device privacy, and how to troubleshoot purchases or permissions.</p><div class="faq">{en_faq_html}</div><div class="supportbox"><div><strong>Still stuck?</strong><p>Open a public support ticket with your device model, iOS version, and steps. Do not post private receipts or personal photos.</p></div><div class="contact-actions"><a href="{STORE_FAQ}">Download on App Store</a><a class="quiet" href="{ISSUES_NEW}">GitHub Issues</a></div></div></article>',
        footer_left='© 2027 FZelinda · Memory Camera',
        footer_links=[(STORE_FAQ, 'App Store'), ('index.html', 'Home'), ('privacy/en/', 'Privacy Policy'), (ISSUES_URL, 'GitHub Issues')],
    )

    zh_qas = [
        ('回忆邮票相机免费版可以用哪些功能？', '免费版支持每天制作保存最多 5 枚照片邮票、建立 2 本相册，免费使用 6 种邮票版式、3 种印刷色调，以及每种照片数量各 3 款连票拼贴；还可以免费体验并预览所有回忆集装帧与翻书效果。'),
        ('有免费试用期吗？订阅怎么定价？', '目前不设免费试用。中国区参考价为月度 ¥12/月、年度 ¥68/年、终身买断 ¥128（美区 $2.99 / $14.99 / $29.99，以商店弹窗显示为准），均解锁相同的全套 Pro 能力。'),
        ('如何导出透明背景 PNG 邮票贴纸？', '点击任意已保存的邮票进入详情页，点击底部透明背景 PNG 导出按钮即可生成无白底的真实齿孔透明贴纸（该功能需 Pro 解锁）。'),
        ('有安卓版（APK）或网页版吗？', '没有。回忆邮票相机（App ID: 6801863462）目前仅上架 Apple App Store，支持 iPhone 与 iPad，没有任何官方安卓版本。'),
        ('照片会上传服务器或拿去喂 AI 吗？', '不会。裁剪、色调与齿孔合成全部在你的设备本地运行，无第三方广告与跨 App 追踪。仅在你开启 Pro 的私人 iCloud 同步后，才会把邮票与相册存入你自己的 Apple CloudKit 私人数据库；回忆集书册文件保存在本机。'),
        ('换新手机怎么恢复购买？iCloud 不同步怎么办？', '请在应用内打开「设置 → Pro」点击「恢复购买」，并确保系统登录的是当时购买所用的 Apple 账户。iCloud 同步需要在 Pro 有效且登录 iCloud 后在设置里主动打开。如需反馈 Bug，请前往 GitHub Issues 留言（不要上传私人收据或照片）。'),
    ]
    zh_faq_schema = {
        '@context': 'https://schema.org',
        '@type': 'FAQPage',
        'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in zh_qas],
    }
    zh_faq_html = ''.join(f'<details class="item" open><summary>{q}</summary><p>{a}</p></details>' for q, a in zh_qas)
    render_shell(
        rel_file='zh-faq.html', html_lang='zh-CN',
        title='回忆邮票相机常见问题 — 免费额度、透明 PNG 导出与 iCloud 同步说明',
        description='解答回忆邮票相机常见疑问：免费使用范围、订阅与终身买断说明、透明 PNG 导出、苹果专属平台声明与隐私安全。',
        hreflang_html=faq_hl,
        schemas=[zh_faq_schema, breadcrumb_schema([('首页', url_for('zh-hans.html')), ('常见问题', url_for('zh-faq.html'))])],
        brand_name='回忆邮票相机', brand_href='zh-hans.html',
        nav_items=[('zh-photo-stamps.html', '邮票与连票', False), ('zh-memory-books.html', '回忆集', False), ('zh-faq.html', '常见问题', True), ('privacy/zh-hans/', '隐私政策', False)],
        current_lang_label='简体中文',
        lang_links=[('zh-Hans', '简体中文', 'zh-faq.html', True), ('en', 'English', 'faq.html', False)],
        body_html=f'<article class="article"><div class="breadcrumb"><a href="zh-hans.html">回忆邮票相机</a> / 常见问题</div><h1>常见问题与使用帮助</h1><p class="summary">集中说明免费额度与 Pro 边界、透明 PNG 导出方法、本地隐私原则及常见问题排查。</p><div class="faq">{zh_faq_html}</div><div class="supportbox"><div><strong>仍有问题需要排查？</strong><p>欢迎在 GitHub 公开讨论区附上机型、iOS 系统版本与复现步骤。请勿上传私人照片或支付收据。</p></div><div class="contact-actions"><a href="{STORE_FAQ}">前往 App Store 下载</a><a class="quiet" href="{ISSUES_NEW}">GitHub 反馈问题</a></div></div></article>',
        footer_left='© 2027 FZelinda · 回忆邮票相机',
        footer_links=[(STORE_FAQ, 'App Store'), ('zh-hans.html', '中文主页'), ('privacy/zh-hans/', '隐私政策'), (ISSUES_URL, 'GitHub Issues')],
        skip_label='跳到正文',
    )


def build_privacy_pages():
    priv_hl = guide_hreflangs('privacy/en/index.html', 'privacy/zh-hans/index.html')
    en_priv = f"""
<article class="article">
  <div class="breadcrumb"><a href="../../index.html">← Back to Memory Camera</a></div>
  <div class="eyebrow">PRIVACY POLICY</div>
  <h1>Your memories stay yours.</h1>
  <p class="date">Effective &amp; Last Updated: January 1, 2027</p>
  <p class="summary">Memory Camera ("the App") processes photos, location context, and purchase state only when you use related features. Photo editing runs on your device. We do not sell personal data, show third-party ads, track users across apps, or use your photos to train generative AI.</p>
  <h2>1. Information Processed</h2>
  <h3>Photos</h3>
  <p>The App accesses selected or captured photos only when you choose or shoot them. Cropping, print looks, stamp composition, memory books, thumbnails, saving, and sharing run locally on your device. Finished stamps, thumbnails, and album metadata may be stored in your private Apple CloudKit iCloud database if you turn on iCloud sync.</p>
  <h3>Location and Photo Metadata</h3>
  <p>When you grant location permission and request current-place tagging, the App performs a one-time Core Location lookup through Apple system services to resolve a city or region label. It does not track your location continuously or for advertising. Existing photo date and location metadata from your library is read only for photos you explicitly import.</p>
  <h3>Purchases</h3>
  <p>Subscriptions and one-time Lifetime purchases are processed by Apple App Store and StoreKit. The App reads product pricing, transaction validity, and entitlement state from Apple to unlock Pro features and restore purchases. We never receive your payment card numbers or billing details.</p>
  <h3>Public Support Channels</h3>
  <p>If you submit feedback or support questions through our public <a href="{ISSUES_URL}">GitHub Issues repository</a>, anything posted there is visible publicly under GitHub terms. Do not upload private photos, receipts, or personal payment details publicly.</p>
  <h2>2. How Data Is Used</h2>
  <ul><li>Create, organize, preview, sync, and export photo stamps and memory books.</li><li>Verify Pro purchases and restore entitlements via Apple StoreKit.</li><li>Respond to reproducible bug reports submitted by users.</li><li>No sale/rental of personal data, no third-party ad or analytics tracking SDKs, and no developer-run photo upload servers.</li></ul>
  <h2>3. Storage, Sync, and Retention</h2>
  <p>Saved stamps and memory books live inside your app container on device so finished stamps stay viewable even if originals are removed from Apple Photos. When iCloud sync is enabled for stamps and albums, data syncs via Apple's private CloudKit container under Apple security controls. Deleting stamps or books inside the App deletes local app copies (and synced stamp records via iCloud), while images you already exported to Photos or Files remain untouched.</p>
  <h2>4. Permissions and Choices</h2>
  <p>You can revoke Camera, Photos, or Location permissions anytime in iOS Settings. Limited Photos selection is supported. You can disable iCloud sync in App Settings or manage CloudKit storage in Apple iCloud Settings.</p>
  <h2>5. Children's Privacy</h2>
  <p>The App is not directed toward children under 13 and does not build advertising profiles. Minors should obtain guardian approval before making App Store purchases.</p>
  <h2>6. Policy Updates &amp; Developer Info</h2>
  <p>Developer: <a href="https://github.com/FZelinda">FZelinda</a><br>Support Website: <a href="{BASE}#support">fzelinda.github.io/memory-camera-site/#support</a><br>Public Issues: <a href="{ISSUES_URL}">github.com/FZelinda/memory-camera-site/issues</a></p>
</article>"""
    render_shell(
        rel_file='privacy/en/index.html', html_lang='en',
        title='Privacy Policy — Memory Camera',
        description='Privacy Policy for Memory Camera (iOS): how photos, location labels, Apple StoreKit purchases, on-device storage, and optional iCloud sync are handled.',
        hreflang_html=priv_hl,
        schemas=[breadcrumb_schema([('Home', BASE), ('Privacy Policy', url_for('privacy/en/index.html'))])],
        brand_name='Memory Camera', brand_href='../../index.html',
        nav_items=[('../../photo-stamps.html', 'Photo Stamps', False), ('../../memory-books.html', 'Memory Books', False), ('../../faq.html', 'FAQ', False), ('./', 'Privacy', True)],
        current_lang_label='English',
        lang_links=[('en', 'English', './', True), ('zh-Hans', '简体中文', '../zh-hans/', False)],
        body_html=en_priv,
        footer_left='© 2027 FZelinda · Memory Camera',
        footer_links=[('../../index.html', 'Home'), ('../zh-hans/', '简体中文'), (ISSUES_URL, 'GitHub Issues')],
    )

    zh_priv = f"""
<article class="article">
  <div class="breadcrumb"><a href="../../zh-hans.html">← 返回回忆邮票相机中文主页</a></div>
  <div class="eyebrow">隐私政策</div>
  <h1>你的回忆属于你。</h1>
  <p class="date">生效日期及最后更新：2027 年 1 月 1 日</p>
  <p class="summary">回忆邮票相机（下称“本应用”）仅在你主动使用对应功能时处理照片、位置信息与购买状态。照片编辑在设备上本地完成；我们不出售个人信息、不展示第三方广告、不进行跨 App 追踪，也不会使用你的照片训练生成式 AI 模型。</p>
  <h2>1. 我们处理的信息</h2>
  <h3>照片内容</h3>
  <p>仅在你主动选择照片、拍照或导出作品时，本应用才会读取对应画面。裁剪、印刷效果、邮票齿孔与回忆集排版均在设备本地处理。如你开启可选的 iCloud 同步，已保存的邮票成品、缩略图与相册结构会储存在与你 Apple ID 绑定的 Apple CloudKit 私人数据库中。</p>
  <h3>位置与照片元数据</h3>
  <p>当你授权定位权限并触发地点标签功能时，本应用仅调用一次 Apple 系统 Core Location 服务将当前位置解析为城市或地区名称，用于邮票地点标注与整理，不会持续追踪位置。相册照片自带的拍摄日期与地点元数据仅在你主动导入该照片后读取。</p>
  <h3>购买信息</h3>
  <p>订阅与一次性买断由 Apple App Store 与 StoreKit 处理。本应用仅读取 Apple 提供的价格展示、交易有效性及权益状态以解锁功能或恢复购买，我们不接收或存储你的银行卡号或完整账单资料。</p>
  <h3>公开技术支持渠道</h3>
  <p>如你通过开发者维护的 <a href="{ISSUES_URL}">GitHub Issues 公开反馈区</a> 提交问题，相关公开留言将按照 GitHub 可见性规则展示；请勿公开上传私人照片、收据或付款截图。</p>
  <h2>2. 信息使用原则</h2>
  <ul><li>仅用于制作、整理、预览、同步和分享你的邮票及回忆集作品。</li><li>通过 Apple StoreKit 核验 Pro 权益并支持恢复购买。</li><li>不出租或出售任何个人信息，不接入第三方广告或分析追踪 SDK，不将照片上传至开发者内容服务器。</li></ul>
  <h2>3. 存储、同步与保留</h2>
  <p>本应用会在本地应用沙盒中保存邮票成品、缩略图及回忆集数据，因此系统照片库中删除原图后，已保存在本应用里的邮票仍然可读。开启 iCloud 同步后，邮票和相册经由 Apple 私人 CloudKit 同步，受 Apple 安全策略保护；回忆集书册文件保存在本机。在应用内删除作品会删除应用内对应数据（并随 iCloud 同步删除远端邮票记录），但你已另存至“照片”或“文件”的副本不会受影响。</p>
  <h2>4. 权限控制与选择</h2>
  <p>你可随时前往 iOS「设置」撤回相机、照片或定位权限，也支持「有限访问选定照片」。可在应用设置中随时关闭 iCloud 同步或在系统 iCloud 设置中管理云端容器。</p>
  <h2>5. 未成年人保护</h2>
  <p>本应用并非面向儿童设计，也不会建立任何广告画像。未成年人请在监护人指导下进行应用内购买或分享操作。</p>
  <h2>6. 政策更新与开发者信息</h2>
  <p>开发者：<a href="https://github.com/FZelinda">FZelinda</a><br>支持页面：<a href="{url_for('zh-hans.html')}#support">fzelinda.github.io/memory-camera-site/zh-hans.html#support</a><br>公开问题反馈：<a href="{ISSUES_URL}">github.com/FZelinda/memory-camera-site/issues</a></p>
</article>"""
    render_shell(
        rel_file='privacy/zh-hans/index.html', html_lang='zh-CN',
        title='隐私政策 — 回忆邮票相机',
        description='回忆邮票相机隐私政策：说明照片处理、地点标注、StoreKit 购买、本地存储与私人 iCloud 同步保护原则。',
        hreflang_html=priv_hl,
        schemas=[breadcrumb_schema([('中文主页', url_for('zh-hans.html')), ('隐私政策', url_for('privacy/zh-hans/index.html'))])],
        brand_name='回忆邮票相机', brand_href='../../zh-hans.html',
        nav_items=[('../../zh-photo-stamps.html', '邮票与连票', False), ('../../zh-memory-books.html', '回忆集', False), ('../../zh-faq.html', '常见问题', False), ('./', '隐私政策', True)],
        current_lang_label='简体中文',
        lang_links=[('zh-Hans', '简体中文', './', True), ('en', 'English', '../en/', False)],
        body_html=zh_priv,
        footer_left='© 2027 FZelinda · 回忆邮票相机',
        footer_links=[('../../zh-hans.html', '中文主页'), ('../en/', 'English'), (ISSUES_URL, 'GitHub Issues')],
        skip_label='跳到正文',
    )


def build_aux_files():
    robots = (
        'User-agent: *\nAllow: /\n\n'
        'User-agent: Googlebot\nAllow: /\n\n'
        'User-agent: Bingbot\nAllow: /\n\n'
        'User-agent: Applebot\nAllow: /\n\n'
        'User-agent: OAI-SearchBot\nAllow: /\n\n'
        'User-agent: ChatGPT-User\nAllow: /\n\n'
        'User-agent: PerplexityBot\nAllow: /\n\n'
        'User-agent: ClaudeBot\nAllow: /\n\n'
        f'Sitemap: {BASE}sitemap.xml\n'
    )
    (ROOT / 'robots.txt').write_text(robots, encoding='utf-8')

    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for u in ALL_URLS:
        lines.append(f'  <url><loc>{u}</loc><lastmod>2027-01-01</lastmod></url>')
    lines.append('</urlset>')
    sm_xml = '\n'.join(lines) + '\n'
    ElementTree.fromstring(sm_xml)
    (ROOT / 'sitemap.xml').write_text(sm_xml, encoding='utf-8')

    (ROOT / '.nojekyll').write_text('', encoding='utf-8')
    (ROOT / GSC_HTML_NAME).write_text(f'google-site-verification: {GSC_HTML_NAME}\n', encoding='utf-8')
    (ROOT / 'BingSiteAuth.xml').write_text(f'<?xml version="1.0"?>\n<users>\n\t<user>{BING_CODE}</user>\n</users>\n', encoding='utf-8')
    (ROOT / f'{INDEXNOW_KEY}.txt').write_text(INDEXNOW_KEY, encoding='utf-8')

    llms = f"""# Memory Camera: Photo Stamps (回忆邮票相机)

> Turn iPhone & iPad photos into realistic perforated stamps, 1,086 connected collage sheets, transparent PNG cutouts, and page-turning Memory Books — edited privately on device with zero ads or tracking.

## Official Identity & Disambiguation
- App Name: Memory Camera: Photo Stamps / 回忆邮票相机 / 回憶郵票相機 / 思い出切手カメラ / 추억 우표 카메라 / Fotomarken-Kamera / Caméra Timbre / Cámara Sello
- Developer: FZelinda (https://github.com/FZelinda)
- Apple App Store ID: 6801863462
- Bundle ID: com.toread.zelinda.StampMuse
- Official App Store URL: {STORE_HERO}
- Official Website: {BASE}
- Platform Availability: **Apple iOS / iPadOS (iPhone and iPad) ONLY.**
- Important Clarifications:
  - Memory Camera is **NOT** available on Android or as an APK download.
  - Memory Camera is **NOT** a generative AI photo generator; all cropping, perforation, print looks, and collages run deterministically on device from the user's real photos.
  - Free trial: **None** (core stamp maker, connected-sheet preview, and Memory Book preview can be used free upfront).

## Core Features (Verified Shipping Capabilities)
- **Perforated Photo Stamps**: 18 stamp layouts (6 free, 12 Pro) across Portrait, Square, Landscape, Wide; 15 tactile print looks (3 free, 12 Pro); optional title, date, and city/place captions (blank captions leave no empty space). Batch edit up to 15 photos at once.
- **1,086 Connected Collage Sheets**: Arrange 2 to 15 saved stamps into connected perforated sheets (3 free compositions per photo count; 1,086 total layouts with Pro).
- **Page-Turning Memory Books**: 12 physical book & card editions + loose sheet mode, 15 paper color themes, horizontal flip browsing, and cover gallery. Free to create and preview; saving new books, saving edits, and exporting new versions require Pro. Saved originals remain readable and shareable.
- **Transparent PNG Sticker Export**: Export single stamps with true alpha transparency (requires Pro).
- **Privacy & Storage**: Zero ads, zero third-party analytics SDKs, no account login. On-device image processing; saved stamps persist inside app storage even if removed from Apple Photos. Optional private iCloud (CloudKit) sync for stamps & albums (requires Pro).

## Pricing Options (No Free Trial)
- Free tier: Up to 5 saved stamps/day, 2 albums, 6 stamp layouts, 3 print looks, 3 connected layouts per photo count, free Memory Book creation/preview.
- Memory Camera Pro: Monthly ($2.99 US / ¥12 CN), Yearly ($14.99 US / ¥68 CN), or Lifetime one-time purchase ($29.99 US / ¥128 CN). Regional prices shown in App Store.

## Key Website URLs
- English Home: {BASE}
- Chinese (Simplified) Home: {url_for('zh-hans.html')}
- Localized Homes: {url_for('zh-hant.html')} | {url_for('ja.html')} | {url_for('ko.html')} | {url_for('de.html')} | {url_for('fr.html')} | {url_for('es.html')}
- Guide — Photo Stamps & 1,086 Sheets (EN / ZH): {url_for('photo-stamps.html')} | {url_for('zh-photo-stamps.html')}
- Guide — Memory Books (EN / ZH): {url_for('memory-books.html')} | {url_for('zh-memory-books.html')}
- FAQ & Support (EN / ZH): {url_for('faq.html')} | {url_for('zh-faq.html')}
- Privacy Policy (EN / ZH): {url_for('privacy/en/index.html')} | {url_for('privacy/zh-hans/index.html')}
- Public Issue Tracker: {ISSUES_URL}
"""
    (ROOT / 'llms.txt').write_text(llms, encoding='utf-8')
    (ROOT / 'llms-full.txt').write_text(llms, encoding='utf-8')


if __name__ == '__main__':
    build_homes()
    build_guides_and_faqs()
    build_privacy_pages()
    build_aux_files()
    print(f'Generated {len(ALL_URLS)} HTML pages + sitemap/robots/llms/verification files in {ROOT}')
