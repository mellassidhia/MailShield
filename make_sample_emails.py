from pathlib import Path

# ---------------------------------------------------------------
# 1. Legitimate emails
# ---------------------------------------------------------------

LEGITIMATE = [
    ("Sara Ben Ali <sara.benali@atlas-university.example>", "", "Meeting notes for Thursday project review",
     "Hi everyone,\n\nHere are the notes from our project review. The next meeting is on Thursday at 10:00.\nThe slides are available at https://atlas-university.example/notes/thursday\n\nThanks,\nSara"),
    ("Omar Trabelsi <omar.trabelsi@atlas-university.example>", "", "Exam schedule for next week",
     "Dear students,\n\nThe exam schedule for next week is now published. Please check your room and time here:\nhttps://atlas-university.example/exams\n\nBest regards,\nOmar Trabelsi"),
    ("Nadia Karray <nadia.karray@fictionalcorp.example>", "", "Quarterly planning agenda",
     "Hello team,\n\nI attached the agenda for the quarterly planning session. We will discuss the roadmap, the hiring plan and the budget review.\nPlease send me your topics before Wednesday.\n\nNadia"),
    ("Atlas Library <no-reply@atlas-university.example>", "", "Your book is ready for pickup",
     "<html><body><p>Hello,</p><p>The book you reserved is ready for pickup at the main desk. It will be held for 5 days.</p><p>You can manage your reservations in your library account: <a href=\"https://library.atlas-university.example/account\">library.atlas-university.example/account</a></p><p>Atlas University Library</p></body></html>"),
    ("Youssef Gharbi <youssef.gharbi@mailbox.example>", "", "Lunch on Friday?",
     "Hey,\n\nAre you free for lunch on Friday? There is a new place near the station and I heard the food is good.\nLet me know and I will book a table.\n\nYoussef"),
    ("Tech Weekly <news@techweekly.example>", "", "Tech Weekly: five articles worth reading",
     "This week in tech:\n\n1. A look at open source databases\n2. How small teams ship faster\n3. A beginner guide to machine learning\n\nRead the full issue: http://techweekly.example/issue/42\n\nYou receive this newsletter because you subscribed on our website."),
    ("Leila Mansour <leila.mansour@fictionalcorp.example>", "", "Code review for the login module",
     "Hi,\n\nI reviewed your changes to the login module. The logic looks good, I only left two small comments about error messages.\nThe review is here: https://git.fictionalcorp.example/review/118\n\nLeila"),
    ("Hatem Jlassi <hatem.jlassi@atlas-university.example>", "", "Thank you for the presentation",
     "Dear colleague,\n\nThank you for the presentation yesterday. The students enjoyed it a lot and several of them asked for your slides.\nWould you be available to give a second session next month?\n\nBest regards,\nHatem"),
    ("Events Team <events@atlas-university.example>", "", "Invitation: graduation ceremony",
     "<html><body><p>Dear graduates,</p><p>We are pleased to invite you and your family to the graduation ceremony on Saturday at 15:00.</p><p><a href=\"https://atlas-university.example/graduation\">Details and registration</a></p><p>The Events Team</p></body></html>"),
    ("Rim Chaouch <rim.chaouch@mailbox.example>", "", "Photos from the trip",
     "Hi!\n\nI finally uploaded the photos from our trip. Here is the album:\nhttps://photos.mailbox.example/album/trip\n\nTell me which ones you want me to print.\n\nRim"),
]

# ---------------------------------------------------------------
# 2. Phishing emails
# ---------------------------------------------------------------

PHISHING = [
    ("ExampleBank Security <alert@examplebank-secure-login.example>", "", "URGENT: Your account will be suspended",
     "DEAR CUSTOMER!!!\n\nWe detected unusual activity on your account. Your account will be suspended in 24 hours.\nVerify your identity immediately to keep access:\nhttp://192.0.2.15/examplebank/login.php"),
    ("QuickParcel Delivery <delivery@quickparcel-tracking.example>", "", "Your package could not be delivered",
     "<html><body><p>Your package could not be delivered because of an unpaid delivery fee of 2.50.</p><p>Pay the fee now or the package will be returned to the sender: <a href=\"http://quickparcel-tracking.example/pay-fee/verify?id=88213\">www.quickparcel.example/track</a></p></body></html>"),
    ("CloudDocs Team <team@clouddocs-support.example>", "", "Your password expires today",
     "Your CloudDocs password expires today. To keep your files, confirm your password now:\nhttp://clouddocs.example@203.0.113.7/reset\n\nIf you do not act, your account will be deleted."),
    ("ShopMart Rewards <prize@shopmart-winners.example>", "", "Congratulations! You won a 500 gift card",
     "Congratulations!!! You are our lucky winner of a 500 gift card.\nClaim your prize in the next 2 hours before it expires:\nhttp://bit.example/claim-now"),
    ("Tax Refund Office <refund@tax-refund-online.example>", "", "Tax refund pending: confirm your details",
     "You have a pending tax refund of 412.80. To receive it, confirm your bank details and your account information here:\nhttp://secure-update.tax-refund-online.example/refund/confirm/account"),
    ("Mail Admin <admin@mailbox-support.example>", "", "Mailbox full: verify to avoid message loss",
     "Your mailbox is 99% full. Verify your account now to avoid losing incoming messages:\nhttp://198.51.100.23/webmail/verify"),
    ("SocialNet Security <security@socialnet-help.example>", "", "Unusual login detected, secure your account",
     "We noticed a login to your account from a new device. If this was not you, secure your account immediately:\nhttp://socialnet-help.example/secure-your-account/login"),
    ("ExampleBank <noreply@exarnplebank.example>", "", "Confirm your card immediately",
     "<html><body><p>Your card has been temporarily blocked. Confirm your card details immediately to unblock it:</p><p><a href=\"http://login.verify.examplebank.card-update.example/confirm\">https://www.examplebank.example/confirm</a></p></body></html>"),
    ("Payroll Department <payroll@payroll-update-center.example>", "", "Salary payment on hold",
     "Your salary payment is on hold because of missing information. Update your details now:\nhttp://payroll-update-center.example/login?user=employee"),
    ("IT Helpdesk <helpdesk@it-helpdesk-verify.example>", "", "Verify your account now or lose access",
     "Dear user,\n\nYour email account will be disabled today. Verify your account now or you will lose access:\nhttp://192.0.2.88/helpdesk/verify"),
]

# ---------------------------------------------------------------
# 3. Spear phishing emails (personalized, calm tone, mostly HTTPS)
# ---------------------------------------------------------------

SPEAR_PHISHING = [
    ("Karim Haddad <karim.haddad@fictionalcorp-finance.example>", "karim.h@mailbox.example", "Budget approval for Q1",
     "Hi Lina,\n\nAs we discussed in Monday's finance meeting, I need your approval on the Q1 budget before the board review on Friday.\nYou can review and approve it here:\nhttps://fictionalcorp-finance.example/approve/q1-budget\n\nThanks,\nKarim"),
    ("Journal Editor <editor@journal-of-netsec.example>", "", "Reviewer request for your paper on network security",
     "Dear Dr. Ben Salah,\n\nWe read your recent paper on intrusion detection and we would like to invite you to review a related submission.\nPlease sign in to the reviewer page to accept or decline:\nhttps://journal-of-netsec.example/reviewer/login\n\nBest regards,\nThe Editorial Office"),
    ("Hosting Support <support@hosting-provider-billing.example>", "", "Server certificate renewal required for mail.fictionalcorp.example",
     "Hello Amine,\n\nThe certificate of mail.fictionalcorp.example expires in 3 days. Renew it from your administrator console to avoid downtime:\nhttps://hosting-provider-billing.example/renew\n\nHosting Support"),
    ("Mourad Kefi <mourad.kefi@mailbox.example>", "", "Resume for the open analyst position",
     "Dear Salma,\n\nI am applying for the data analyst position you posted last week. My resume and portfolio are available here:\nhttps://docs-share.example/cv-mourad-kefi\n\nThank you for your time,\nMourad Kefi"),
    ("Atlas University Registrar <registrar@atlas-university-portal.example>", "", "Student grade correction request, course CS201",
     "<html><body><p>Dear Prof. Trabelsi,</p><p>A student of your course CS201 submitted a grade correction request. Please review it in the registrar system: <a href=\"https://atlas-university-portal.example/grades/edit\">atlas-university.example/grades</a></p><p>Registrar's Office</p></body></html>"),
    ("Delta Parts Billing <billing@deltaparts-invoices.example>", "accounts@mailbox.example", "Invoice 2291 from your supplier Delta Parts",
     "<html><body><p>Hello Nour,</p><p>Please find invoice 2291 for the March delivery. Payment is due next week. You can view and download it here: <a href=\"https://deltaparts-invoices.example/invoice/2291\">deltaparts.example/invoice/2291</a></p><p>Delta Parts Billing</p></body></html>"),
    ("Rim Chaouch <rim.chaouch@docs-share.example>", "", "Shared folder: project timeline",
     "Hi Hichem,\n\nAs discussed on Tuesday's call, I shared the project timeline with you. You can open the folder here:\nhttps://docs-share.example/folder/project-timeline\n\nRim"),
    ("Mr. Fakhfakh <ceo.fakhfakh@fictionalcorp-mail.example>", "", "Quick favor for the client event",
     "Hi Ines,\n\nI am in a meeting and cannot call. I need you to buy five gift cards of 100 for the client event tonight and send me the codes by reply.\nI will reimburse you tomorrow. Please keep this between us for now.\n\nThanks,\nFakhfakh"),
    ("Code Platform <notifications@codeplatform-access.example>", "", "Your repository access will expire",
     "Hello Walid,\n\nThe access token used by your repository fictional-api will expire in 2 days. Generate a new one in your settings to keep your builds running:\nhttps://codeplatform-access.example/settings/tokens\n\nCode Platform"),
    ("Conference Office <office@confreg-2027.example>", "", "Conference registration confirmation: please verify your details",
     "Dear Dr. Mansour,\n\nThank you for registering to the 2027 Applied Security Conference. Please verify your registration details so we can print your badge:\nhttps://confreg-2027.example/verify-registration\n\nConference Office"),
]

# ---------------------------------------------------------------
# 4. Write the .eml files
# ---------------------------------------------------------------


def write_eml(folder, number, sender, reply_to, subject, body):
    lines = [f"From: {sender}"]
    if reply_to:
        lines.append(f"Reply-To: {reply_to}")
    content_type = "text/html" if body.lstrip().startswith("<") else "text/plain"
    lines += ["To: recipient@mail.example", f"Subject: {subject}", f"Content-Type: {content_type}; charset=utf-8", "", body, ""]
    path = Path("sample_emails") / folder / f"{folder}_{number:02d}.eml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


for folder, emails in [("legitimate", LEGITIMATE), ("phishing", PHISHING), ("spear_phishing", SPEAR_PHISHING)]:
    for number, (sender, reply_to, subject, body) in enumerate(emails, start=1):
        write_eml(folder, number, sender, reply_to, subject, body)
    print(f"{len(emails)} emails written in sample_emails/{folder}")