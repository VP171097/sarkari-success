"""Qualification tags shared by the fetcher (extraction) and the landing-page builder."""
import re

QUALS = [
 ('8th-pass', '8th Pass', r'\b8th\b|class 8\b'),
 ('10th-pass', '10th Pass', r'\b10th\b|\bmatric|\bSSLC\b|class 10\b|\bhigh school\b'),
 ('12th-pass', '12th Pass', r'\b12th\b|\bintermediate\b|10\s?\+\s?2|class 12\b|higher secondary|\bHSC\b'),
 ('graduate', 'Graduate', r'(?<!post )(?<!post-)\bgraduat|\bdegree\b|\bbachelor|\bB\.?\s?A\b|\bB\.?\s?Sc\b|\bB\.?\s?Com\b|\bBBA\b|\bBCA\b'),
 ('post-graduate', 'Post Graduate', r'post[\s-]?graduat|\bmaster|\bM\.?\s?Sc\b|\bMBA\b|\bMCA\b|\bM\.?\s?Tech\b|\bPG\b'),
 ('iti', 'ITI', r'\bITI\b'),
 ('diploma', 'Diploma', r'diploma|polytechnic'),
 ('engineering', 'Engineering (B.E / B.Tech)', r'\bB\.?\s?E\b|\bB\.?\s?Tech\b|engineering'),
]
QUAL_RX = [(s, n, re.compile(r, re.I)) for s, n, r in QUALS]


def qual_tags(text):
    return [s for s, _, rx in QUAL_RX if rx.search(text or '')]
