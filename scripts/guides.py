"""Original editorial text used on the category pages and post pages: practical guidance written by us,
so those pages carry more than a list of links. Facts here are general process advice, never dates or numbers."""
import html
e = lambda s: html.escape(str(s or ''), quote=True)

B = 'blog/%s.html'
# key -> (heading, [paragraphs], [(blog slug, link text)])
SECTION = {
 'jobs': ('How to use this list of government jobs', [
    'Start with the closing date, not the title. A notice with a week left needs your documents ready today, while one with a month left gives you time to read the full notification. Open a post to see its dates, application fee, age limit and eligibility before you decide.',
    'Check three things first: whether your qualification matches the post, whether your age (with any category relaxation) fits, and whether you can arrange the photo, signature and certificates the form asks for. If any of the three is missing, fix it before you start the form, because most portals do not let you edit after final submission.',
    'Every post links to the official notification and the official apply page. Apply only on the official website, and never pay anyone to "confirm" a seat. Genuine recruitment never asks for money outside the stated application fee.'],
   [('how-to-read-a-government-job-notification', 'How to read a notification'), ('understanding-age-limit-and-relaxation', 'Age limit and relaxation'), ('documents-needed-for-sarkari-job-application', 'Documents you need'), ('fake-job-offers-and-recruitment-scams', 'Avoid fake job offers')]),
 'results': ('How to check a result and what to do next', [
    'A result is usually published as a PDF of roll numbers (a merit or selection list) or as a login-based scorecard. Keep your roll number or registration number and date of birth handy, then use the official link on the post to open it.',
    'If your name is in the list, the next stage is normally document verification, a physical test or a skill test, or counselling, depending on the exam. Read the notice that comes with the result, because the reporting date and the documents to carry are usually stated there.',
    'If you are not selected, check the cut-off for your category and the scorecard. That tells you how far you were and which section to improve before the next attempt.'],
   [('how-to-check-sarkari-result-and-next-steps', 'Check your result and next steps'), ('answer-key-and-objection-process', 'Answer key and objections')]),
 'admit': ('How to download an admit card and prepare for exam day', [
    'The admit card, also called a hall ticket, is released a few days before the exam, and sometimes an exam city slip comes earlier so you can plan travel. Use your registration number and date of birth or password on the official page to download it.',
    'Check every detail the moment you download: name, photo, signature, exam date, shift, reporting time and centre address. If anything is wrong, contact the organising body straight away instead of on exam day.',
    'Print it clearly, carry a valid photo ID, and visit the centre location a day before if you can. Reporting time is a hard deadline at most centres.'],
   [('admit-card-checklist-before-exam-day', 'Admit card checklist for exam day')]),
 'answer': ('How answer keys and objections work', [
    'A provisional answer key lets you compare your responses with the official ones and estimate your marks. It is often followed by a window in which you can raise an objection against an answer you believe is wrong.',
    'Objections usually need supporting proof and sometimes a fee per question, and they close on a stated date. After the window ends, the body publishes a final key, and the result is prepared from the final key, not the provisional one.'],
   [('answer-key-and-objection-process', 'Answer key and objection process')]),
 'admission': ('How to use the admission notices', [
    'University and college admission forms differ in eligibility, entrance requirement and fees, so read the prospectus before you pay. Note the last date for the form, the date for correction, and the dates for counselling or merit lists.',
    'Keep scanned copies of your mark sheets, identity proof, photo and signature ready in the size and format the portal asks for.'],
   [('photo-and-signature-upload-guide', 'Photo and signature upload guide'), ('online-application-form-mistakes', 'Common form mistakes')]),
 'syllabus': ('How to use the syllabus and exam pattern pages', [
    'The syllabus and exam pattern tell you how many sections the paper has, how marks are split and whether there is negative marking. Plan your study time by weight, not by interest, and spend the first days on the subjects with the most marks.',
    'Always compare a coaching or blog summary with the official syllabus PDF, because patterns change between recruitment cycles.'],
   [('study-plan-for-working-candidates', 'Study plan for working candidates'), ('ssc-upsc-railway-banking-which-exam', 'Which exam should you choose?')]),
 'yojna': ('How to check eligibility for a government scheme', [
    'Each scheme has its own eligibility rules, such as age, income, state of residence or category. Read the eligibility section first, then the list of documents, and confirm the same details on the official scheme portal.',
    'Apply only through the official portal or an authorised government centre. Official schemes do not charge an agent fee for registering.'],
   [('sarkari-yojana-eligibility-and-apply-safely', 'Scheme eligibility and applying safely'), ('sarkari-job-terms-explained', 'Common terms explained')]),
 'upcoming': ('What upcoming vacancies mean', [
    'An upcoming entry is an announcement that a recruitment is expected, often before the full notification is out. Dates can change, so use it to start preparing and to check the official website regularly, not as a final schedule.'],
   [('how-to-read-a-government-job-notification', 'How to read a notification')]),
}
GENERIC = ('How to use these updates', [
    'Open any post to see its key dates, fee, age limit, eligibility and the links to the official notification. Confirm every detail on the official website before applying.'],
   [('how-to-read-a-government-job-notification', 'How to read a notification'), ('fake-job-offers-and-recruitment-scams', 'Avoid fake job offers')])

def block(h, paras, links):
    return ('<section class="guide"><h2>%s</h2>%s<p class="glinks">Read more: %s</p></section>' % (
        e(h), ''.join('<p>%s</p>' % e(p) for p in paras),
        ' · '.join('<a href="%s">%s</a>' % (B % s, e(t)) for s, t in links)))

def section_guide(kind):
    return block(*SECTION.get(kind, GENERIC))

def post_next_steps(k):
    h, paras, links = SECTION.get(k, GENERIC)
    return block('What to do next', paras[:2], links[:3])

def at_a_glance(p, k, label, d):
    """A plain-language summary made only from this post's own fields."""
    bits = []
    t = p['title']; org = p.get('org')
    bits.append(f'This is a {label.lower().rstrip("s") if k != "yojna" else "scheme"} update' + (f' from {org}' if org and org.lower() not in t.lower() else '') + '.')
    if p.get('vacancy'): bits.append(f"The notice lists {p['vacancy']}.")
    if p.get('last_date') and k in ('jobs', 'admission', 'yojna', 'upcoming'): bits.append(f"The last date shown is {p['last_date']}.")
    if d.get('fees'): bits.append('An application fee is listed; see the fee table below for the category-wise amounts.')
    if d.get('age'): bits.append('Age limits are given below, along with any relaxation the notice mentions.')
    if d.get('elig'): bits.append('Check the eligibility table to confirm your qualification fits before you start the form.')
    if len(bits) < 3: return ''
    return '<section class="glance"><h2>At a glance</h2><p>' + e(' '.join(bits)) + '</p></section>'
