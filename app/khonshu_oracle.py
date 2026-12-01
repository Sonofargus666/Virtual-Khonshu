"""Original, local daily fortune-cookie messages, chosen deterministically per date."""
from __future__ import annotations
from datetime import date
import hashlib

ORACLES = {
    'en': [
        'The moon cannot finish your work. It can only reveal the path.',
        'Even gods respect the courage of a second attempt.',
        'A small step in darkness is still a step forward.',
        'Your patience may be limited. Your choices need not be.',
        'Do not ask the night for certainty. Ask it for perspective.',
        'The strongest promise is the one you quietly keep.',
        'If the road is unclear, begin with the stone beneath your feet.',
        'Rest is not surrender. Return when your mind is ready.',
        'An unfinished task is not a verdict on your worth.',
        'The stars are distant. Your next action is not.',
        'A wise mortal knows when to speak and when to begin.',
        'The moon watches mistakes without declaring them destiny.',
        'One honest effort outweighs a hundred dramatic excuses.',
        'Even an ancient temple began with a single stone.',
        'Curiosity is a better guide than fear of looking foolish.',
        'Quiet progress rarely announces itself. Make it anyway.',
        'Your plans are not prisoners of yesterday.',
        'Do not confuse a difficult hour with a difficult life.',
        'A measured answer can hold more power than a loud decree.',
        'The night gives you silence. Use some of it well.',
    ],
    'tr': [
        'Ay yolunu aydınlatır; adımları yine sen atarsın.',
        'İkinci denemeye cesaret etmek de bir başarıdır.',
        'Karanlıkta atılan küçük bir adım bile ilerlemedir.',
        'Sabırsız olabilirsin; kararların aceleci olmak zorunda değil.',
        'Geceden kesinlik değil, yeni bir bakış açısı iste.',
        'En güçlü söz, sessizce yerine getirdiğin sözdür.',
        'Yol belirsizse önce ayağının altındaki taşa bak.',
        'Dinlenmek yenilmek değildir. Hazır olduğunda dön.',
        'Yarım kalan bir iş, senin değerini belirlemez.',
        'Yıldızlar uzak, sıradaki adımın ise hemen önünde.',
        'Bilgelik bazen konuşmakta değil, başlamaktadır.',
        'Ay hataları görür ama onları kader ilan etmez.',
        'Tek bir içten çaba, yüz bahaneden daha değerlidir.',
        'En eski tapınak bile ilk taşla başladı.',
        'Merak, yanlış görünme korkusundan daha iyi bir rehberdir.',
        'Sessiz ilerleme de ilerlemedir.',
        'Bugünkü kararların dünün planlarına mahkûm değil.',
        'Zor geçen bir saat, zor bir hayat demek değildir.',
        'Ölçülü bir söz, gür bir ses kadar güçlü olabilir.',
        'Gece sana sessizlik sunar. Bir kısmını iyi kullan.',
    ],
}

def oracle_for_day(day: date | None = None, language: str = 'en') -> str:
    day = day or date.today()
    language = language if language in ORACLES else 'en'
    seed = f'VirtualKhonshuMoonOracle-v1:{day.isoformat()}:{language}'.encode('utf-8')
    index = int(hashlib.sha256(seed).hexdigest()[:12], 16) % len(ORACLES[language])
    return ORACLES[language][index]


def clean_oracle_claim(value):
    """Keep only a valid local date and the original revealed quote."""
    if not isinstance(value, dict):
        return {}
    try:
        day = date.fromisoformat(value['day']).isoformat()
        language = value['language']
        text = value['text']
        if language not in ORACLES or not isinstance(text, str) or not text.strip() or len(text) > 500:
            return {}
        return {'day': day, 'language': language, 'text': text}
    except (ValueError, TypeError, KeyError):
        return {}


def claim_oracle(previous, day=None, language='en'):
    """One reveal per local calendar day; same quote remains available to read."""
    day = day or date.today()
    previous = clean_oracle_claim(previous)
    if previous and previous['day'] >= day.isoformat():
        return previous, False
    language = language if language in ORACLES else 'en'
    return {'day': day.isoformat(), 'language': language,
            'text': oracle_for_day(day, language)}, True
