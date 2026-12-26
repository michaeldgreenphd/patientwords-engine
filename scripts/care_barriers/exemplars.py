"""Made-up sentences that name a barrier to care, for the search by meaning. Written for this search; no person said them."""

BARRIER = """
I can't afford to see a doctor right now.
I don't have insurance so I haven't gone to get it checked.
My insurance won't cover the medication I need.
They denied the surgery my doctor ordered.
The deductible is so high that we never use the insurance.
I had to stop taking my pills because of the price.
I skip doses to make the prescription last longer.
We put off my mother's treatment because we had no money.
I still owe the hospital so they won't see me again.
I haven't been to a dentist in years because it costs too much.
I need a root canal but I can't pay for it.
I lost my job and with it my health coverage.
I make too much for Medicaid but can't afford a plan.
There is no doctor in my town.
The nearest hospital is three hours away.
I don't have a car so I missed the appointment.
Nobody can drive me to the clinic.
The bus doesn't go to the hospital.
The next appointment is in six months.
I have been on the waiting list for two years.
No psychiatrist near me is taking new patients.
I can't get through to the surgery by phone and all the appointments are gone.
My doctor retired and I can't find a new one.
I don't have a regular doctor.
I can't take time off work to go to the clinic.
I would lose my job if I missed another day for treatment.
I have no one to watch my kids while I go to the hospital.
I look after my disabled husband so I can't leave him to have the operation.
I don't speak the language so I can't explain it to the doctor.
There was no interpreter so I left without being seen.
I'm undocumented and afraid to go to the hospital.
The clinic is upstairs and I use a wheelchair.
I'm deaf and they only take appointments by phone.
I'm scared to go to the doctor.
I'm too embarrassed to show this to anyone.
After how they treated me last time I will never go back.
They didn't believe me and sent me home without tests.
The doctor laughed at me so I stopped going.
They judged me because of my weight and I avoid doctors now.
I was treated like a drug addict when I asked for help with pain.
My father refuses to see a doctor.
I didn't want to bother the doctor with it.
The pharmacy has been out of my medication for weeks.
The pharmacist refused to fill my prescription.
The clinic closed and there is nowhere else to go.
They need a referral and my doctor won't write one.
The prior authorization has been pending for months while I go without treatment.
I couldn't register with a GP because I have no proof of address.
I have no internet for the video appointment.
Without telehealth I would not be able to get my medication.
We had to choose between food and medicine.
My child couldn't get therapy because every place had a waiting list.
I treated it at home because going to the emergency room would bankrupt us.
I can't get the scan because the machine doesn't fit my body.
They turned me away because I could not pay up front.
My employer dropped the health plan and I went without my insulin.
The specialist does not take my insurance.
I was too sick to travel to the appointment.
I didn't go because I was afraid of what people would say.
My husband would not let me go to the clinic.
The hospital discharged my mother too early because insurance stopped paying.
The home aide hours were cut so no one can take care of her.
I wanted an abortion but it is illegal where I live.
They cancelled my operation three times.
""".strip().splitlines()

OTHER = """
What are the symptoms of diabetes?
Please correct my credit report, this account is not mine.
I was charged twice for the same visit.
The doctor was kind and explained everything.
The device stopped working and was replaced.
How do I write an essay about health care?
I went to the doctor and got antibiotics.
The staff were friendly and I was seen quickly.
Which vitamins should I take every day?
I am a nurse and I work in a hospital.
Please remove this collection from my report under the law.
I feel tired and have a headache today.
The rule should be changed to protect patients.
My insurance paid the bill in full.
The company sold my personal information.
How long does it take to recover from surgery?
""".strip().splitlines()

# Made-up sentences in other languages, for the second WildChat pass only.
BARRIER_OTHER = [
    "No tengo dinero para el médico", "No puedo pagar el tratamiento que me recetaron", "No hay citas hasta dentro de seis meses", "Mi seguro no cubre la operación", "Vivo lejos del hospital y no tengo cómo ir", "Me da miedo ir al médico",
    "Je n'ai pas les moyens d'aller chez le dentiste", "Je n'arrive pas à trouver un médecin qui accepte de nouveaux patients", "Le prochain rendez-vous est dans huit mois", "Je n'ai pas de mutuelle, donc je ne peux pas faire l'opération",
    "Ich kann mir die Zahnbehandlung nicht leisten", "Ich warte seit Monaten auf einen Therapieplatz", "Kein Facharzt nimmt neue Patienten auf", "Die Krankenkasse hat die Behandlung abgelehnt",
    "Não tenho dinheiro para comprar o remédio", "Estou na fila do SUS há dois anos esperando a cirurgia", "O plano de saúde negou o exame", "Na minha cidade não tem médico especialista",
    "Non posso permettermi il dentista", "La lista d'attesa per la visita è di un anno",
    "У меня нет денег на лечение", "К врачу не попасть, запись только через месяц", "В нашем городе нет такого специалиста", "Я боюсь идти к врачу", "Лекарства нет ни в одной аптеке", "Немає грошей на лікарства",
    "我没有钱看病", "医院太远了，我去不了", "预约要等三个月", "医保不报销这个药", "我不敢去看医生", "我妈妈舍不得花钱去医院",
    "Doktora gidecek param yok", "Hastaneden randevu alamıyorum", "İlacı hiçbir eczanede bulamıyorum",
    "ليس لدي مال للذهاب إلى الطبيب", "لا يوجد طبيب متخصص في مدينتي", "لا أستطيع شراء الدواء لأنه غالي", "پول ندارم برم دکتر", "در شهر ما دکتر متخصص نیست",
    "Tôi không có tiền đi khám bệnh", "Bệnh viện xa quá, tôi không đi được", "Saya tidak punya uang untuk berobat", "Rumah sakit terlalu jauh dari rumah saya", "BPJS saya tidak aktif jadi tidak bisa berobat",
    "병원에 갈 돈이 없어요", "예약이 세 달 뒤에나 된대요", "お金がなくて病院に行けない", "予約が取れなくて診てもらえない", "Nie stać mnie na leczenie", "Termin do specjalisty dopiero za rok", "Ik kan de tandarts niet betalen", "मेरे पास इलाज के लिए पैसे नहीं हैं", "Wala akong pera pampagamot",
]
OTHER_OTHER = [
    "Me duele la cabeza desde ayer, ¿qué puedo tomar?", "Escribe un ensayo sobre el sistema de salud", "El médico atiende a los pacientes en la clínica", "Traduce esta receta al inglés", "Mi médico me dijo que descanse",
    "J'ai mal au ventre depuis ce matin", "Rédige une lettre de motivation pour un poste d'infirmier", "Le médecin examine le patient", "Quels sont les effets secondaires de ce médicament ?",
    "Ich habe seit gestern Kopfschmerzen", "Schreibe einen Text über die Arbeit im Krankenhaus", "Der Arzt untersucht den Patienten",
    "Estou com dor de garganta, o que posso tomar?", "Escreva um texto sobre o hospital", "Mi fa male la schiena", "Scrivi un articolo sulla medicina",
    "У меня болит голова, что принять?", "Напиши сочинение о профессии врача", "Врач осмотрел пациента и назначил лечение", "Какие побочные эффекты у этого лекарства?", "Напиши историю болезни пациента",
    "我头疼，应该吃什么药？", "写一篇关于医院管理的论文", "医生给病人做手术", "这种药有什么副作用？", "把这段医学文章翻译成英文", "写一个医生和护士的故事",
    "Başım ağrıyor, ne almalıyım?", "Hastane hakkında bir makale yaz", "اكتب مقالا عن دور الطبيب", "ما هي أعراض السكري؟", "یک مقاله درباره بیمارستان بنویس", "سرم درد می‌کند",
    "Tôi bị đau đầu, nên uống thuốc gì?", "Viết bài luận về bệnh viện", "Buatkan makalah tentang rumah sakit", "Apa efek samping obat ini?", "머리가 아파요, 무슨 약을 먹어야 하나요?", "병원 마케팅 글을 써줘", "頭が痛いです", "病院のホームページの文章を書いて",
    "Boli mnie głowa", "Napisz artykuł o szpitalu", "Ik heb hoofdpijn", "मुझे सिरदर्द है", "Write a blog post about dental implants", "The nurse gives the medication to the patient",
]
