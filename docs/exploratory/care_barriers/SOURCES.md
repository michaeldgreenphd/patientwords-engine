# Sources: used, not searched, turned down

Exploratory. Licenses were read on 2026-12-26 by an AI, for each dataset card or site that could be opened. This is not legal advice. The counts are cases found by a search, not rates.

## Used

| Source | Searched | Passages read | In the pool | License | In this repository |
|---|---|---|---|---|---|
| [Public comments on US federal rules](https://registry.opendata.aws/mirrulations/) | 3,965,613 comments in comment files (dockets) on health topics, from the Mirrulations copy of regulations.gov | 37,578 | 21,230 | Not clear. Two AI checks disagreed on whether the comments may be repeated, so none is quoted | IDs and labels |
| [Patients quoted in open research articles](https://huggingface.co/datasets/common-pile/pubmed) | 1,268,647 quoted passages in the articles of the Common Pile copy of PubMed Central | 24,560 | 7,211 | CC BY 4.0 or CC0, per article (CC BY-SA was allowed, but no article in the pool has it) | Sentence, with a link to the article |
| [Device reports by patients to the FDA (MAUDE)](https://www.fda.gov/medical-devices/medical-device-reporting-mdr-how-report-medical-device-problems/mdr-data-files) | 226,403 voluntary reports in the FDA's own raw files | 11,830 | 3,165 | US government work, public domain | Sentence, with the report number |
| [Hacker News comments](https://huggingface.co/datasets/open-index/hacker-news) | 37,585,653 comments | 10,915 | 3,091 | The copy is ODC-BY; the comments belong to their authors | IDs and labels |
| [NHS Choices comments, England, 2008 to 2010](https://huggingface.co/datasets/ascorbic/nhs-choices-comments) | 15,338 comments on hospitals and practices | 6,700 | 2,645 | Open Government Licence v3.0 | Sentence, with credit |
| [Complaints to the US Consumer Financial Protection Bureau](https://huggingface.co/datasets/Mouwiya/cfpb-consumer-complaints) | 3,815,251 complaint texts | 7,700 | 1,374 | No clear license on the copy | IDs and labels |
| [Stack Exchange posts, 28 sites](https://archive.org/details/stackexchange) | 5,270,287 posts and comments from the public dumps on the Internet Archive | 3,300 | 335 | CC BY-SA, version per post | Sentence, with a link, where the license is recorded |
| [WildChat conversations with ChatGPT](https://huggingface.co/datasets/allenai/WildChat-4.8M) | 3,199,860 conversations, the whole open version | 15,078 | 77 | ODC-BY covers the collection, not the messages | IDs and labels |
| Other open chat sets | 814,938 messages | 1,815 | 69 | See below the table | Sentence for four sets, IDs and labels for two |

Credit:

- Research articles: each row links to its article, where the authors are named. CC BY asks for credit, a link to the license and a note on changes: single sentences are quoted. Asterisks, participant codes, and age or sex in brackets after a quote were removed. Nothing else was changed.
- NHS Choices: Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
- Stack Exchange: each row links to the post, where its author is named, and gives the license version.
- MAUDE: FDA, Manufacturer and User Facility Device Experience. A report is one person's account. It does not show that the device caused anything.

The other open chat sets:

| Set | License | In this repository |
|---|---|---|
| OpenAssistant/oasst2 | Apache 2.0 | sentence |
| Anthropic/hh-rlhf (helpful part) | MIT | sentence |
| lmarena-ai/arena-human-preference-140k | CC BY 4.0 for the prompts | sentence |
| lmarena-ai/arena-human-preference-100k | CC BY 4.0 for the prompts | sentence |
| lmarena-ai/arena-human-preference-55k | Apache 2.0 tag, Kaggle terms not read | IDs and labels |
| nbertagnolli/counsel-chat | none stated for the texts | IDs and labels |

Many prompts in `hh-rlhf` and `oasst2` were written by contributors for a training set, who may have invented a story. Every instance from these two sets is marked doubtful.

## Found and probably usable, but not searched

- England GP reviews, 2022 to 2024 (Open Government Licence).
- UK Parliament petitions (Open Government Licence).
- UK Welsh Parliament petitions.
- ESConv and EmpatheticDialogues (conversations written by paid contributors).
- ThoughtTrace.
- Interview transcripts deposited with articles or at Figshare, Zenodo, OSF, Dataverse and Mendeley.
- BlenderBot 3x and Search Arena 24k.
- Community Alignment, ToxicChat, Arena Expert and Agent sets, LLM-jp, and three medical question sets (MeQSum, LiveQA, MEDIQA 2021).

The first seven were left out because the environment's safety check stopped the step that would have copied files from hosts that this container cannot reach. The rest were left out for time.

Anthropic's "Your thoughts on AI: public interviews" (187,098 interviews, CC BY 4.0) was not downloaded either. Downloading it counts as agreeing not to identify or contact anyone, and that is for Michael to agree to.

## Turned down (113 entries)

"Not found" means that no license was seen on the pages that could be opened.

| Source | License seen | Why not |
|---|---|---|
| Access to therapy for child sexual abuse survivors, caregivers, Canada (PMC10655970) | CC BY 4.0 | The license is fine, but caregivers never speak in the transcript, so their words cannot be separated reliably. Most comments are about a program they had already attended. |
| Agent Arena alignment cases | CC BY 4.0 (tag) | 300 cases from 296 sessions, chosen for model behaviour and not for what users said about themselves. |
| AI Observatory annotations | mixed-see-licenses | No text. Its labels could help filter other sets, but HealthChat-11K does that better for health. |
| Amod/mental_health_counseling_conversations and its re-uploads | other | Gated. Ungated re-uploads exist under other accounts, but using them would sidestep the owner's gate. |
| Arena Llama-3-70b battles | Apache 2.0 (tag) | Fewer than 1,000 single-turn rows according to its size tag. |
| AskAPatient phrase set (bigbio/ask_a_patient) | CC BY 4.0 | Phrases of a few words, with no statement about getting care. |
| Asta user interactions (Allen Institute for AI) | ODC-BY | Literature searches, not personal statements. |
| Australian Royal Commission into Aged Care submissions | Final report is CC BY 4.0; submissions not found | It was not found where submissions are served or on what terms. The CC BY report may quote witnesses and could be checked later. |
| Australian sets: TGA DAEN medical devices, South Australia HCSCC complaint summaries, NSW HCCC, Queensland consumer complaints (National-Digital/qld-consumer-complaints) | South Australia: CC BY; Queensland: CC BY 3.0 AU; TGA and NSW: not found | None carries a complainant's own words that could be identified as such. |
| BA1Z1D/uk-petitions-legislations-matching | CC BY 4.0 | Too small, and already covered by the full petitions set. |
| Bluesky, Tildes, Blog Authorship Corpus, YouTube-Commons, Common Crawl sets | uploader's tags | The tags were set by the people who scraped the text, not by its authors. |
| California DMHC Independent Medical Review Determinations, Trend | CC BY (per a catalogue listing) | Real insurer refusals of care, but written by officials in the third person, so not a person's own words. Could serve as background on what insurers refuse. |
| Canada, House of Commons committee briefs | Speaker's Permission (excludes briefs) | Briefs need each author's permission. Transcripts may be quoted non-commercially, but few witnesses are patients speaking about themselves. |
| Care Opinion (UK, Ireland, Australia) | CC BY-NC-SA 4.0 | The words are exactly right and the license would allow non-commercial republishing with credit and share-alike, but scripted access needs a subscription or a request. |
| Care Opinion API v2 | CC BY-NC-SA 4.0 for the stories | Costs money and needs an account. |
| CFPB live Consumer Complaint Database, API and bulk CSV | CC0 as listed in the API description | The narrative column was removed in August 2026. Only coded fields remain. Scripts written for the old API will find no text. |
| CFPB/consumer-finance-complaints (CFPB's own Hugging Face repo) | CC0 1.0 | Holds only a loading script that fetches CFPB's live file, which no longer has narratives. Useful to cite for the license and for field definitions. |
| ChatBench (Microsoft) | CC BY 4.0 | Only exam questions (MMLU); nobody describes their own life. |
| Chatbot Arena conversations 33k | not found (README access denied) | Gated. Ungated re-uploads by third parties exist (for example agie-ai/lmsys-chatbot_arena_conversations, with no license); using them would get around the gate, so they are turned down too. |
| ChatGPT donation corpus from India, Nigeria, Brazil and Pakistan | not found | Text needs an access request. |
| CHQ-Summ (Yahoo) | depends on Yahoo Webscope L6 | The text cannot be had without the gated Yahoo corpus. |
| City 311 systems (San Francisco, New York, Philadelphia, Pittsburgh, Austin, San Diego, Los Angeles) | San Diego: license text not found; 311-data/2024: GPL 3.0 (set by the uploader); others not recorded | Most cities publish no resident text, and the one that appears to is about potholes, dumping and graffiti, not health care. |
| claritystorm/cfpb-consumer-complaints (Hugging Face) | not recorded | A 1,000-row sample that advertises a paid full set. |
| Collective Cognition chats | MIT | A 3.3 MB file. The license itself looks fine; the site's own terms were not opened. |
| compar:IA on Hugging Face (Ministry of Culture) | not found (README access denied) | Gated. |
| Curai medical question pairs | not found | Not real people's statements about their own care. |
| davidheineman/consumer-finance-complaints-large (Hugging Face) | Apache 2.0 (set by the uploader) | Redundant copy ending 2 January 2025, with a software license that does not match CFPB's own statement. |
| Druglib.com drug reviews (UCI 461) | conflicting | Reported terms forbid redistribution, and the set is far smaller than the Drugs.com one. |
| Drugs.com drug reviews (UCI 462) | conflicting | The stated license conflicts with reports that the site's terms forbid it. |
| Dryad deposits with transcripts | CC0 (g8c0r3s and wstqjq32v, per snippets) | Needs an account, which the rules forbid. g8c0r3s is the only real loss; a person could look at it by hand. |
| Effective Altruism Forum | CC BY 4.0 for posts from 1 December 2022 | The license is unusually good for a forum, but personal accounts of barriers to care are too rare to be worth a pass. |
| emperor-mew/regulations-dockets | other: federal-works-and-cc0-card-metadata | Docket metadata only; no comment text is offered on the card. |
| FDA CAERS / HFCS (food, supplement and cosmetic events), openFDA food/event | CC0 1.0 Universal | Only coded reactions, outcomes, products, age and sex. No text field. |
| FDA drug adverse events (FAERS) and tobacco problem reports, openFDA | CC0 1.0 Universal | FDA's field notes say the drug event field summary.narrativeincludeclinical does NOT include Case Narrative. Tobacco reports are coded only. |
| Gated CFPB copies on Hugging Face (Karmane, dspoka, paperswithbacktest) | not found | Gated, and redundant with the open copies. |
| GPT4All prompt generations and datalake | Apache 2.0 (prompt generations) | The first is a mixed set with unclear authorship. The second would fit well, but no downloadable copy was found. |
| Harvard Dataverse sets with restrictions or unclear terms | 3NQWRO custom terms; 340EZH restricted; ANEET7 CC0 | 3NQWRO is worth a second look by a person: large, women only, on antenatal care. Turned down until its custom terms are read. |
| Health Canada Medical Device Incidents | not found | Company-written text, off topic, license not found. |
| Health forums (Mayo Clinic Connect, HealthUnlocked, MedHelp, HealthBoards, Patient.info, PatientsLikeMe, Health Rising, Diabetes UK, TuDiabetes) | none open found | Terms forbid it or no open license was found, and none offers an open data file. |
| HealthBench and HealthBench Professional (OpenAI) | MIT (HealthBench) | Test material, not people describing their own barriers. The Professional card also asks users not to publish examples. |
| HealthCareMagic, iCliniq and MedDialog | none on the data | Scraped from doctors' question sites, with no license for the text. |
| healthtalk.org (DIPEx) | All use by permission | Terms require permission. |
| HHS, Medicare and Medicaid complaint records, including CMS nursing home health deficiencies | not found | No open set with beneficiaries' own words was found. |
| Hugging Face copies and samples of MAUDE (williamTLmiller, codesentineldata, Niazch, KudoMago, hemanth17, gridlinegpu, mxwashington) | Mixed: CC BY-NC 4.0; CC BY 4.0; 'to be decided by the authors'; MIT; Apache 2.0; CC BY 4.0; CC0, in the order listed | FDA offers the same reports free with a clearer license and the fields that identify patient reporters. These are samples, have no description, hold only IDs, or lack the adverse event files. |
| Hugging Face copies of VAERS (chrisvoncsefalvay/vaers-outcomes, vaers-narrative-generation, metaboulie/VAERS-openai-embedded) | Apache 2.0 on vaers-outcomes (set by the uploader) | Using a copy would step around the captcha at the source, the writer cannot be identified, and the yield is low. |
| huhucheck/HealthChat | not found | Not real people, and no license. |
| ICPSR and openICPSR | ICPSR restricted-use terms; license for 123302 not found | Gated, or login expected and no license found. |
| India insurance ombudsman awards (dakshchpra12/bima-sahayak-ombudsman-awards) and Hanrakio/Ombudsman-decisions (Hugging Face) | no-license-granted-research-use-only (first); not seen (second) | The first states that no license is granted and leaves complainants' names in place; the second is gated. Neither is in the complainant's words. |
| Indic Arena Hard v2 | not recorded | A translated benchmark, not people's own words. |
| InVivoGPT | not found | A good match in kind (donated chats), but only code appears to be released. |
| Ireland, Houses of the Oireachtas committee submissions | Oireachtas (Open Data) PSI Licence, which applies CC BY 4.0; third-party material excluded | No collection of patients' own submissions located, and the status of submissions is unclear. |
| Irish Ombudsman casebook | Irish PSI license | Reuse is allowed, but the cases are written by officials. |
| janduplessis886/gp_surgery_reviews_fake_and_real (Hugging Face) | not found | Contains invented reviews, going by its title. |
| K-QA (K Health patient questions) | MIT | The license is fine, but the questions are one-line medical questions with almost no circumstances. Not worth a pass. |
| Korean and French petition sets on Hugging Face | Korean card: MIT (set by the uploader). French card: Licence Ouverte 2.0 | Not English. No evidence was found that the Korean government licensed the text under MIT; the uploader set that label. |
| Lemmy comments (RinaL/lemmy-world-comments, pennydata/lemmy-world sets, and the Lemmy API) | apache-2.0 tag set by the uploader; no license found for the posts | The file has no comment ID and no community name, so IDs cannot be published and communities that copy Reddit posts cannot be removed. The pennydata post set deliberately leaves out post text. |
| LLMChat (Hatakeyama team) | CC0 for questions and ratings | 2,139 test questions, not personal statements. The license itself is fine. |
| LMSYS-Chat-1M | own license agreement | Gated; already turned down before this search. |
| Mastodon (mastodon.social and the Zenodo-ML instance crawl) | other | The largest server's reported terms forbid collection, and the crawl has no license. |
| Medication QA (MedInfo 2019) | CC BY 4.0 | The license is fine, but the questions say nothing about the person's circumstances. |
| MEDIQA 2019 (question entailment and question answering) | CC BY 4.0 | The license is fine, but there is nothing new to use: the largest part is not patients' words, one part repeats LiveQA, at least 15 of the 101 consumer questions are already in MeQSum, and none of the rest names a barrier. |
| MedRedQA, MediQ_AskDocs and similar r/AskDocs sets | not checked further | Reddit content is excluded. |
| MetaFilter and Ask MetaFilter | none; authors keep copyright | Authors keep copyright, the open file has no text, and the pages would have to be scraped. If IDs alone are wanted, titles and tags in the Infodump could point to threads. |
| Microsoft Copilot, Perplexity and Mistral user chats | not found | No public set of real user chats was found from any of the three. Microsoft published a report and an article on Copilot health use, without data. |
| Mozilla Data Collective (Common Voice successor), including its compar:IA copy | varies by dataset | Login and license acceptance required. |
| Nepali HealthChat | Apache 2.0 (tag) | The card does not say where the dialogues come from, so they cannot be treated as real people's words. |
| New South Wales Parliament rural health inquiry submissions | Author copyright; republication barred | The terms appear to bar republication. |
| New Zealand Health and Disability Commissioner decisions | No open license found | Written by investigators, and no permission to republish was found. |
| New Zealand Parliament select committee submissions | Site CC BY; submissions listed as third-party material | A third-party copy of the site's terms lists select committee submissions among material owned by others, so they fall outside the open license. |
| NHS website reviews (formerly NHS Choices) | Open Government Licence in general; not confirmed for reviews | The license of today's reviews is unclear, and no open file was found. (The 2008 to 2010 comments are a separate file that the health service published itself. Those were used.) |
| No Robots | CC BY-NC 4.0 | Written examples, not real users. |
| Ontario Patient Ombudsman and other Canadian complaint records | not found | Not the complainant's words and no reuse license found. No open Canadian set of complaint narratives was found. |
| OpenAI coval | not found | The prompts are synthetic, and no license was seen. |
| openFDA device reports (API) | CC0 1.0 | Using the service counts as accepting its terms. The FDA's own raw files, which ask for nothing, were used instead. |
| Other Anthropic usage releases | CC BY 4.0 (enabling-independent-research) | No raw text. For Anthropic's December 2025 interview study of about 81,000 people, no public transcripts were found. |
| Other state insurance department sets (Connecticut, Washington, Oregon) and the NAIC complaint database | not found | Searches found no open set carrying the complainant's words. |
| Patient Voices digital stories (Pilgrim Projects) | Creative Commons, non-commercial, no derivatives (search text) | The no-derivatives term makes excerpting and labelling doubtful, and the material is video without an open transcript file . |
| philschmid/sharegpt-raw | other | Another copy of the same scrape, with the license given only as "other". |
| PIPPA | Apache 2.0 | Role-play fiction. A statement about care would be the character's, not the person's. |
| PRISM alignment | CC BY 4.0 for the people's text | Its card binds users not to try to identify people. The set was searched before that line was weighed; its 10 confirmed passages were left out of the pool. |
| PsyTAR (askapatient.com antidepressant reviews) | CC BY 4.0 | The license is good, but a script has nothing to fetch: the only supplement on PubMed Central is a 12 KB Word file, too small to hold 891 reviews. |
| Qualitative Data Repository (QDR, Syracuse) | QDR Standard Access Conditions | Login and acceptance of terms required. |
| Quora question sets | unknown | Question pairs carry no personal account, and there is no license. |
| real-human-conversations | not found | Reddit content. |
| Reddit-derived health sets on Zenodo and figshare | not checked further | Reddit content is excluded. |
| regulations.gov API v4 (direct) | regulations.gov User Notice; no data license found | Needs sign-up at any useful volume. Mirrulations carries the same JSON without a key. |
| ro-h/regulatory_comments and ro-h/regulatory_comments_api | None stated | No license on the card, small, includes names, and everything in it can be taken from Mirrulations. |
| SaferProducts.gov incident reports (ascorbic/saferproducts-incident-reports on Hugging Face) | No named license; public information statement quoted on the card | The reuse wording is good and the words are real, but the topic is product hazards, so statements about getting care would be incidental. Reconsider only if the pool is short. |
| Scraped ChatGPT conversations from Reddit links | not found | Reddit-derived, and no license. |
| Search Arena v1 7k | CC BY 4.0 for user prompts | An earlier subset of Search Arena 24k, so it would only add duplicates. The license itself is fine. The note on Reddit citations in model replies under Search Arena 24k very likely applies here too. |
| ShareChat | CC BY-NC 4.0 with its own agreement (search snippet) | Gated, and partly collected through Reddit posts. |
| ShareGPT Chinese-English 90k | Apache 2.0 tag set by a re-uploader | A translated copy of the ShareGPT scrape, so part of it is not people's own words, with the same rights problem. |
| ShareGPT copies, ShareLM, chatlogs.net | uploader's tags | Scraped or re-uploaded chats. The rights of the re-uploader are not shown. |
| sharetrawl | CC BY-NC 4.0 (search snippet) | Gated, and it includes ShareChat, which was partly collected through Reddit posts. |
| Stack Exchange official data dump (login route) | CC BY-SA content, delivered behind an acknowledgement | Needs a login and a click to accept terms. The content itself is available through the ungated copies above. |
| State Medicaid Section 1115 waiver comments (Medicaid.gov portals) | Not found | No scriptable listing and no license confirmed. Worth a person opening the portal once, because the content looks strong. CMS-2026-2047 in Mirrulations covers Medicaid work requirements for now. |
| StudyChat | not found (not opened) | Gated. A third party, KrisQ/StudyChat, calls itself "Public ungated mirror of wmcnicho/StudyChat"; using it would get around the gate, so it is turned down too. |
| Texas Department of Insurance complaints | not found | One coded record per complaint; no narrative column found. The full column list was not confirmed. |
| UK Covid-19 Inquiry, Every Story Matters | Not found | Raw stories are restricted. The public records are summaries, and no reuse terms were found. |
| UK Data Service ReShare, open level | CC BY 4.0 | Openly licensed, but mostly providers and not about reaching health care. Five users at most. |
| UK Data Service ReShare, safeguarded or closed | UK Data Service End User Licence | Gated. Only the documentation is open. |
| UK Data Service study 858174 | not checked further | Needs an account. |
| UK Parliamentary and Health Service Ombudsman decisions | Open Government Licence v3.0 | The license is fine, but the text is not the complainant's. Real delays and refusals of care, told by officials. |
| UK, Scottish, Welsh and Australian parliament submissions | mixed | Copyright or a separate license rests with the people who wrote them. |
| US congressional hearing records (govinfo) | 17 U.S.C. 105 for government works; third-party material excepted | Few patient statements spread through very long documents, and private witnesses' written statements are not clearly free to reuse. |
| Usenet archives (Internet Archive Usenet Historical Collection; wizzense/Usenet-Corpus-1980-2013; OwnedByDanes sets) | none found (Internet Archive); other (wizzense) | Gated or paid on Hugging Face. The Internet Archive files have no license, identify the posters, and need heavy parsing. |
| VA Patient Advocate Tracking System | not found | The data are not public. |
| VAERS (US Vaccine Adverse Event Reporting System) | not found | The captcha blocks scripted download, the narrative mixes writers, and the topic is reactions to vaccines already given, so access barriers are rare. |
| VisionArena-Chat and VisionArena-Battle | LMArena VisionArena agreement | Access itself counts as accepting terms, and the terms forbid passing the data on. |
| Yahoo Answers original corpora (Webscope L6 and others) | Yahoo data sharing agreement | Gated: request and signature. |
| Yahoo Answers, open Hugging Face copies | unknown | There is no license and the text comes from a corpus behind a signed agreement. Using an open re-upload would sidestep that gate, the same ground on which the Amod re-uploads and the original Yahoo corpora are turned down. |
| "You tell me" behaviour change conversations (Regensburg) | not found | Good fit in topic (people explain what stops them from eating better), but no license was seen, participants were told to play a persona, and only the German is their own wording. Reconsider if the OSF page shows an open license. |
| Zenodo records that are restricted or embargoed | Some carry a CC BY 4.0 label | A CC BY label on Zenodo does not mean the files are open. Scripts must also check access_right = open. |
