"""
Seed script for demo reports, users, and tag assignments.

Creates:
- 1 demo user (pro tier)
- 1 admin user
- 25 sample reports across 5 sources with realistic content
- Tag assignments for reports
"""

import asyncio
import sys
from datetime import datetime, timedelta
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select
from app.database import get_db
from app.models.user import User, UserRole, SubscriptionTier, SubscriptionStatus
from app.models.report import Report, ReportStatus
from app.models.source import Source
from app.models.tag import Tag, ReportTag
import bcrypt


def hash_password(password: str) -> str:
    """Hash password using bcrypt directly (avoids passlib version issues)."""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


# ── Demo reports data ──────────────────────────────────────────────────
# 25 reports: 15 translated, 5 pending, 5 processing/failed

DEMO_REPORTS = [
    # ── Brookings (5 reports, 4 translated, 1 pending) ──
    {
        "source_slug": "brookings",
        "title_en": "The Future of US-Iran Relations: Opportunities and Challenges",
        "summary_en": "This report examines the evolving dynamics of US-Iran relations, exploring diplomatic opportunities, economic sanctions, and regional security implications in the post-JCPOA era.",
        "content_en": "The relationship between the United States and Iran remains one of the most consequential dynamics in the Middle East. This analysis explores the current state of affairs, examining diplomatic channels, economic pressures, and the role of regional actors in shaping the trajectory of bilateral relations.\n\nThe Joint Comprehensive Plan of Action (JCPOA) represented a landmark diplomatic achievement, but its unraveling has created new challenges. The maximum pressure campaign imposed significant economic costs on Iran while also limiting diplomatic flexibility for the United States. As both nations navigate this complex landscape, understanding the incentives and constraints facing each side is crucial.\n\nRegional dynamics play an equally important role. Iran's relationships with Iraq, Syria, Lebanon, and Yemen create a web of strategic interests that any bilateral framework must address. Similarly, US alliances with Gulf states and Israel add layers of complexity to any diplomatic initiative.\n\nEconomic considerations are central to this analysis. Sanctions have severely impacted Iran's economy, reducing oil exports and limiting access to international financial systems. However, enforcement challenges and growing trade with China and Russia have partially offset these impacts.\n\nLooking ahead, several scenarios merit consideration. A return to diplomatic engagement could unlock economic benefits for both sides while addressing proliferation concerns. Alternatively, continued confrontation risks escalation and further destabilization of an already volatile region.",
        "title_fa": "آینده روابط ایران و آمریکا: فرصت‌ها و چالش‌ها",
        "summary_fa": "این گزارش پویایی‌های در حال تحول روابط ایران و آمریکا را بررسی می‌کند و فرصت‌های دیپلماتیک، تحریم‌های اقتصادی و پیامدهای امنیت منطقه‌ای را در دوران پسابرجام کاوش می‌نماید.",
        "content_fa": "رابطه بین ایالات متحده و ایران یکی از مهم‌ترین پویایی‌های خاورمیانه باقی مانده است. این تحلیل وضعیت فعلی امور را بررسی می‌کند و کانال‌های دیپلماتیک، فشارهای اقتصادی و نقش بازیگران منطقه‌ای در شکل‌دهی مسیر روابط دوجانبه را مورد کاوش قرار می‌دهد.\n\nبرنامه جامع اقدام مشترک (برجام) دستاوردی دیپلماتیک بزرگ بود، اما فروپاشی آن چالش‌های جدیدی ایجاد کرده است. کمپین فشار حداکثری هزینه‌های اقتصادی قابل توجهی بر ایران تحمیل کرد و در عین حال انعطاف‌پذیری دیپلماتیک ایالات متحده را نیز محدود ساخت.\n\nپویایی‌های منطقه‌ای نقش به همان اندازه مهمی ایفا می‌کنند. روابط ایران با عراق، سوریه، لبنان و یمن شبکه‌ای از منافع استراتژیک ایجاد می‌کند که هر چارچوب دوجانبه‌ای باید به آن بپردازد.\n\nملاحظات اقتصادی در محور این تحلیل قرار دارند. تحریم‌ها تأثیر شدیدی بر اقتصاد ایران گذاشته و صادرات نفت را کاهش داده و دسترسی به سیستم‌های مالی بین‌المللی را محدود کرده است.\n\nبا نگاه به آینده، چندین سناریو شایسته بررسی هستند. بازگشت به تعامل دیپلماتیک می‌تواند منافع اقتصادی را برای هر دو طرف فراهم کند و در عین حال نگرانی‌های مربوط به گسترش هسته‌ای را برطرف سازد.",
        "authors": ["Suzanne Maloney", "Robert Einhorn"],
        "status": ReportStatus.TRANSLATED,
        "days_ago": 2,
        "tags": ["iran", "middle-east", "diplomacy", "sanctions"],
    },
    {
        "source_slug": "brookings",
        "title_en": "Cybersecurity Threats to Critical Infrastructure: A Comprehensive Assessment",
        "summary_en": "An analysis of emerging cyber threats targeting energy grids, financial systems, and communications infrastructure in the United States and allied nations.",
        "content_en": "The cybersecurity landscape has undergone a dramatic transformation in recent years. Nation-state actors, criminal organizations, and hacktivist groups increasingly target critical infrastructure systems that underpin modern society.\n\nThis report provides a comprehensive assessment of the threat landscape, examining vulnerabilities in energy grids, financial networks, water treatment facilities, and telecommunications systems. Drawing on classified briefings and open-source intelligence, we identify the most pressing risks and recommend policy responses.\n\nKey findings include the growing sophistication of ransomware attacks against municipal systems, the persistent threat of supply chain compromises, and the emerging risks associated with Internet of Things (IoT) deployments in operational technology environments.\n\nThe report also examines international cooperation frameworks, including the Budapest Convention on Cybercrime and bilateral agreements between the US and key allies. We assess the effectiveness of current deterrence strategies and propose enhancements to public-private partnership models.",
        "title_fa": "تهدیدات امنیت سایبری برای زیرساخت‌های حیاتی: ارزیابی جامع",
        "summary_fa": "تحلیلی از تهدیدات سایبری نوظهور که شبکه‌های انرژی، سیستم‌های مالی و زیرساخت‌های ارتباطی در ایالات متحده و کشورهای متحد را هدف قرار می‌دهند.",
        "content_fa": "چشم‌انداز امنیت سایبری در سال‌های اخیر دستخوش تحولی چشمگیر شده است. بازیگران دولتی، سازمان‌های مجرمانه و گروه‌های هکتیویست به طور فزاینده‌ای سیستم‌های زیرساختی حیاتی را که زیربنای جامعه مدرن هستند هدف قرار می‌دهند.\n\nاین گزارش ارزیابی جامعی از چشم‌انداز تهدید ارائه می‌دهد و آسیب‌پذیری‌ها در شبکه‌های انرژی، شبکه‌های مالی، تأسیسات تصفیه آب و سیستم‌های مخابراتی را بررسی می‌کند.\n\nیافته‌های کلیدی شامل پیچیدگی روزافزون حملات باج‌افزاری علیه سیستم‌های شهری، تهدید مداوم نفوذ در زنجیره تأمین و خطرات نوظهور مرتبط با استقرار اینترنت اشیا در محیط‌های فناوری عملیاتی است.",
        "authors": ["Chris Meserole", "Darrell M. West"],
        "status": ReportStatus.TRANSLATED,
        "days_ago": 5,
        "tags": ["cyber", "security", "technology"],
    },
    {
        "source_slug": "brookings",
        "title_en": "Climate Finance in Developing Nations: Bridging the Investment Gap",
        "summary_en": "Examining strategies to mobilize private capital for climate adaptation and mitigation projects in emerging economies.",
        "content_en": "Climate change disproportionately affects developing nations, yet these countries face the greatest barriers to financing adaptation and mitigation efforts. This report examines innovative financial mechanisms designed to bridge the climate investment gap.\n\nWe analyze blended finance structures, green bond markets, and carbon credit trading systems that can channel private capital toward climate-resilient development. Case studies from Southeast Asia, Sub-Saharan Africa, and Latin America illustrate both successes and challenges.\n\nThe report proposes a framework for multilateral development bank reform that could significantly increase climate finance flows to developing nations while maintaining fiscal sustainability.",
        "title_fa": "تأمین مالی اقلیمی در کشورهای در حال توسعه: پر کردن شکاف سرمایه‌گذاری",
        "summary_fa": "بررسی راهبردهایی برای بسیج سرمایه خصوصی برای پروژه‌های سازگاری و کاهش اثرات تغییرات اقلیمی در اقتصادهای نوظهور.",
        "content_fa": "تغییرات اقلیمی به طور نامتناسبی بر کشورهای در حال توسعه تأثیر می‌گذارد، با این حال این کشورها با بزرگترین موانع برای تأمین مالی تلاش‌های سازگاری و کاهش اثرات مواجه هستند. این گزارش سازوکارهای مالی نوآورانه‌ای را که برای پر کردن شکاف سرمایه‌گذاری اقلیمی طراحی شده‌اند بررسی می‌کند.\n\nما ساختارهای تأمین مالی ترکیبی، بازارهای اوراق قرضه سبز و سیستم‌های تجارت اعتبار کربن را تحلیل می‌کنیم.",
        "authors": ["Amar Bhattacharya"],
        "status": ReportStatus.TRANSLATED,
        "days_ago": 8,
        "tags": ["climate", "economy", "development"],
    },
    {
        "source_slug": "brookings",
        "title_en": "Artificial Intelligence and National Security: Strategic Implications",
        "summary_en": "How AI is reshaping defense capabilities, intelligence analysis, and strategic competition between great powers.",
        "content_en": "Artificial intelligence is transforming the national security landscape in profound ways. From autonomous weapons systems to intelligence analysis, AI capabilities are reshaping how nations defend their interests and project power.\n\nThis report examines the strategic implications of AI development across three dimensions: military applications, intelligence enhancement, and economic competitiveness. We assess the current state of AI capabilities in the United States, China, and other leading nations.\n\nThe analysis highlights the dual-use nature of AI technologies, the challenges of establishing governance frameworks, and the risks of an AI arms race. We propose principles for responsible AI development in national security contexts.",
        "title_fa": "هوش مصنوعی و امنیت ملی: پیامدهای استراتژیک",
        "summary_fa": "چگونه هوش مصنوعی توانمندی‌های دفاعی، تحلیل اطلاعاتی و رقابت استراتژیک بین قدرت‌های بزرگ را بازتعریف می‌کند.",
        "content_fa": "هوش مصنوعی چشم‌انداز امنیت ملی را به شکلی عمیق متحول می‌کند. از سیستم‌های تسلیحاتی خودمختار گرفته تا تحلیل اطلاعاتی، توانمندی‌های هوش مصنوعی نحوه دفاع ملت‌ها از منافعشان و اعمال قدرت را بازتعریف می‌کنند.\n\nاین گزارش پیامدهای استراتژیک توسعه هوش مصنوعی را در سه بعد بررسی می‌کند: کاربردهای نظامی، ارتقای اطلاعاتی و رقابت‌پذیری اقتصادی.",
        "authors": ["Michael E. O'Hanlon", "Chris Meserole"],
        "status": ReportStatus.TRANSLATED,
        "days_ago": 12,
        "tags": ["ai", "security", "defense", "technology"],
    },
    {
        "source_slug": "brookings",
        "title_en": "Education Reform in the Post-Pandemic Era",
        "summary_en": "Assessing the long-term impacts of COVID-19 on K-12 education and proposing evidence-based reform strategies.",
        "content_en": "The COVID-19 pandemic exposed and exacerbated deep inequalities in the American education system. Learning loss, mental health challenges, and widening achievement gaps demand urgent and sustained policy responses.\n\nThis report analyzes the current state of K-12 education three years after the pandemic, drawing on the latest assessment data and longitudinal studies. We find that while some recovery has occurred, significant gaps remain, particularly among low-income students and students of color.",
        "authors": ["Michael Hansen"],
        "status": ReportStatus.PENDING,
        "days_ago": 3,
        "tags": ["education", "us-domestic"],
    },

    # ── CSIS (5 reports, 3 translated, 1 pending, 1 processing) ──
    {
        "source_slug": "csis",
        "title_en": "China's Military Modernization and Its Implications for Regional Security",
        "summary_en": "A detailed assessment of China's defense spending, force structure reforms, and power projection capabilities across the Indo-Pacific.",
        "content_en": "China's military modernization represents the most significant shift in the Indo-Pacific security balance in decades. The People's Liberation Army has undergone dramatic structural reforms, introduced advanced weapons systems, and expanded its operational reach far beyond China's immediate periphery.\n\nThis report provides a comprehensive assessment of China's military transformation, examining organizational reforms, capability development, and strategic doctrine. We analyze the implications for US alliance structures, regional deterrence, and the balance of power in the Taiwan Strait, South China Sea, and broader Indo-Pacific.\n\nDefense spending trends indicate continued prioritization of naval modernization, space and cyber capabilities, and nuclear force expansion. The PLA Navy's carrier program, submarine fleet modernization, and amphibious warfare capabilities signal growing power projection ambitions.\n\nStrategic implications for the United States and its allies are profound. We recommend enhanced deterrence measures, strengthened alliance interoperability, and sustained investment in emerging technologies to maintain strategic stability.",
        "title_fa": "نوسازی نظامی چین و پیامدهای آن برای امنیت منطقه‌ای",
        "summary_fa": "ارزیابی دقیق هزینه‌های دفاعی چین، اصلاحات ساختار نیروها و توانمندی‌های قدرت‌نمایی در سراسر هند-اقیانوسیه.",
        "content_fa": "نوسازی نظامی چین نشان‌دهنده مهم‌ترین تغییر در تعادل امنیتی هند-اقیانوسیه در دهه‌های اخیر است. ارتش آزادی‌بخش خلق دستخوش اصلاحات ساختاری چشمگیری شده، سیستم‌های تسلیحاتی پیشرفته معرفی کرده و دامنه عملیاتی خود را بسیار فراتر از محیط اطراف فوری چین گسترش داده است.\n\nاین گزارش ارزیابی جامعی از تحول نظامی چین ارائه می‌دهد و اصلاحات سازمانی، توسعه توانمندی و دکترین استراتژیک را بررسی می‌کند.\n\nروند هزینه‌های دفاعی نشان‌دهنده اولویت‌بندی مداوم نوسازی نیروی دریایی، توانمندی‌های فضایی و سایبری و گسترش نیروی هسته‌ای است.",
        "authors": ["Bonnie Lin", "Matthew P. Funaiole"],
        "status": ReportStatus.TRANSLATED,
        "days_ago": 1,
        "tags": ["china", "military", "security", "asia-pacific"],
    },
    {
        "source_slug": "csis",
        "title_en": "The Role of Sanctions in Modern Statecraft",
        "summary_en": "Evaluating the effectiveness of economic sanctions as foreign policy tools, with case studies on Russia, Iran, and North Korea.",
        "content_en": "Economic sanctions have become the preferred instrument of coercion for the United States and its allies. This report evaluates the effectiveness of sanctions regimes against Russia, Iran, and North Korea, examining both intended and unintended consequences.\n\nOur analysis draws on economic data, diplomatic records, and interviews with policymakers to assess whether sanctions achieve their stated objectives. We find that sanctions are most effective when combined with diplomatic engagement and least effective when used as a substitute for strategy.\n\nThe report also examines the costs of sanctions to the imposing countries and the growing challenge of sanctions evasion through cryptocurrency, alternative payment systems, and third-country intermediaries.",
        "title_fa": "نقش تحریم‌ها در دیپلماسی مدرن",
        "summary_fa": "ارزیابی اثربخشی تحریم‌های اقتصادی به عنوان ابزارهای سیاست خارجی، با مطالعات موردی درباره روسیه، ایران و کره شمالی.",
        "content_fa": "تحریم‌های اقتصادی به ابزار ارجح اجبار برای ایالات متحده و متحدانش تبدیل شده‌اند. این گزارش اثربخشی رژیم‌های تحریمی علیه روسیه، ایران و کره شمالی را ارزیابی می‌کند و هم پیامدهای مورد نظر و هم پیامدهای ناخواسته را بررسی می‌نماید.\n\nتحلیل ما بر داده‌های اقتصادی، اسناد دیپلماتیک و مصاحبه با سیاست‌گذاران متکی است.",
        "authors": ["Emily Kilcrease", "Matthew Reynolds"],
        "status": ReportStatus.TRANSLATED,
        "days_ago": 6,
        "tags": ["sanctions", "iran", "russia", "foreign-policy"],
    },
    {
        "source_slug": "csis",
        "title_en": "Digital Authoritarianism: The Global Spread of Surveillance Technology",
        "summary_en": "How authoritarian regimes leverage digital surveillance tools to suppress dissent and monitor populations.",
        "content_en": "The proliferation of digital surveillance technologies has empowered authoritarian regimes worldwide to monitor, track, and suppress their populations at unprecedented scale. This report documents the global spread of surveillance capabilities and their implications for democracy and human rights.\n\nWe examine the role of Chinese technology companies in exporting surveillance systems, the use of Pegasus spyware by governments, and the growing market for facial recognition and social media monitoring tools.",
        "title_fa": "اقتدارگرایی دیجیتال: گسترش جهانی فناوری نظارت",
        "summary_fa": "چگونه رژیم‌های اقتدارگرا از ابزارهای نظارت دیجیتال برای سرکوب مخالفان و پایش جمعیت‌ها استفاده می‌کنند.",
        "content_fa": "گسترش فناوری‌های نظارت دیجیتال به رژیم‌های اقتدارگرا در سراسر جهان قدرت داده است تا جمعیت‌های خود را در مقیاسی بی‌سابقه نظارت، ردیابی و سرکوب کنند.",
        "authors": ["James Andrew Lewis"],
        "status": ReportStatus.TRANSLATED,
        "days_ago": 10,
        "tags": ["technology", "human-rights", "china", "cyber"],
    },
    {
        "source_slug": "csis",
        "title_en": "Nuclear Deterrence in a Multipolar World",
        "summary_en": "Reassessing nuclear deterrence doctrines as China expands its nuclear arsenal and Russia modernizes its strategic forces.",
        "content_en": "The nuclear balance is shifting from a bilateral US-Russia framework to a tripolar dynamic involving China. This report examines the implications for deterrence stability, arms control, and strategic planning.",
        "authors": ["Rebecca Hersman"],
        "status": ReportStatus.PENDING,
        "days_ago": 4,
        "tags": ["nuclear", "security", "arms-control"],
    },
    {
        "source_slug": "csis",
        "title_en": "Supply Chain Resilience in the Semiconductor Industry",
        "summary_en": "Analyzing vulnerabilities in the global semiconductor supply chain and strategies for diversification.",
        "content_en": "The semiconductor industry represents a critical vulnerability in the global technology supply chain. Concentration of advanced chip manufacturing in Taiwan creates strategic risks that the United States and its allies are only beginning to address.",
        "authors": ["Sujai Shivakumar"],
        "status": ReportStatus.PROCESSING,
        "days_ago": 7,
        "tags": ["technology", "trade", "economy"],
    },

    # ── RAND (5 reports, 3 translated, 1 pending, 1 failed) ──
    {
        "source_slug": "rand",
        "title_en": "The Impact of Autonomous Weapons Systems on Military Doctrine",
        "summary_en": "This study examines how autonomous weapons systems are changing military doctrine, force structure, and the laws of armed conflict.",
        "content_en": "Autonomous weapons systems represent a paradigm shift in warfare. As machine learning and robotics advance, militaries worldwide are grappling with fundamental questions about the role of human judgment in combat decisions.\n\nThis research examines the implications of autonomous systems across the spectrum of military operations, from intelligence gathering and logistics to direct combat. We analyze the technological maturity of current systems, projected timelines for deployment, and the doctrinal changes needed to effectively integrate autonomous capabilities.\n\nThe legal and ethical dimensions are equally complex. International humanitarian law requires meaningful human control over the use of force, but the boundaries of this principle remain contested. We propose a framework for evaluating the appropriate level of human supervision for different types of autonomous military systems.\n\nOur analysis draws on wargaming exercises, technical assessments, and interviews with military planners from the United States, United Kingdom, and allied nations.",
        "title_fa": "تأثیر سیستم‌های تسلیحاتی خودمختار بر دکترین نظامی",
        "summary_fa": "این مطالعه بررسی می‌کند که چگونه سیستم‌های تسلیحاتی خودمختار دکترین نظامی، ساختار نیرو و قوانین مخاصمات مسلحانه را تغییر می‌دهند.",
        "content_fa": "سیستم‌های تسلیحاتی خودمختار نشان‌دهنده تغییری بنیادین در جنگ هستند. با پیشرفت یادگیری ماشین و رباتیک، ارتش‌های سراسر جهان با سؤالات اساسی درباره نقش قضاوت انسانی در تصمیمات جنگی دست و پنجه نرم می‌کنند.\n\nاین پژوهش پیامدهای سیستم‌های خودمختار را در طیف عملیات نظامی بررسی می‌کند، از جمع‌آوری اطلاعات و لجستیک گرفته تا جنگ مستقیم.\n\nابعاد حقوقی و اخلاقی نیز به همان اندازه پیچیده هستند. حقوق بشردوستانه بین‌المللی کنترل معنادار انسانی بر استفاده از زور را الزامی می‌کند، اما مرزهای این اصل همچنان مورد مناقشه است.",
        "authors": ["Forrest E. Morgan", "Benjamin Boudreaux"],
        "status": ReportStatus.TRANSLATED,
        "days_ago": 3,
        "tags": ["military", "ai", "defense", "international-law"],
    },
    {
        "source_slug": "rand",
        "title_en": "Mental Health Services for Veterans: Gaps and Solutions",
        "summary_en": "Identifying gaps in veteran mental health services and recommending evidence-based interventions to improve access and outcomes.",
        "content_en": "Mental health remains one of the most pressing challenges facing the veteran population. Despite significant investments in VA healthcare, access barriers, stigma, and treatment gaps persist. This report identifies key service gaps and recommends evidence-based solutions.\n\nWe analyze data from the Veterans Health Administration, DOD health records, and community surveys to map the current landscape of veteran mental health services. Our findings highlight disparities in rural access, wait times for specialized care, and the underutilization of evidence-based treatments.",
        "title_fa": "خدمات بهداشت روان برای کهنه‌سربازان: شکاف‌ها و راه‌حل‌ها",
        "summary_fa": "شناسایی شکاف‌ها در خدمات بهداشت روان کهنه‌سربازان و ارائه مداخلات مبتنی بر شواهد برای بهبود دسترسی و نتایج.",
        "content_fa": "بهداشت روان یکی از فوری‌ترین چالش‌های پیش روی جمعیت کهنه‌سربازان باقی مانده است. علیرغم سرمایه‌گذاری‌های قابل توجه در مراقبت‌های بهداشتی وزارت امور کهنه‌سربازان، موانع دسترسی، انگ و شکاف‌های درمانی همچنان وجود دارند.",
        "authors": ["Rajeev Ramchand"],
        "status": ReportStatus.TRANSLATED,
        "days_ago": 9,
        "tags": ["healthcare", "us-domestic", "defense"],
    },
    {
        "source_slug": "rand",
        "title_en": "Countering Disinformation in Democracies",
        "summary_en": "Strategies for building societal resilience against information warfare without compromising free expression.",
        "content_en": "Democratic societies face an unprecedented challenge from organized disinformation campaigns. State and non-state actors exploit open information environments to sow discord, undermine trust in institutions, and manipulate public opinion.\n\nThis report examines the disinformation ecosystem, analyzing the tactics, techniques, and procedures used by adversaries. We assess the effectiveness of current countermeasures, from platform moderation and media literacy to government responses.",
        "title_fa": "مقابله با اطلاعات نادرست در دموکراسی‌ها",
        "summary_fa": "راهبردهایی برای ایجاد تاب‌آوری اجتماعی در برابر جنگ اطلاعاتی بدون به خطر انداختن آزادی بیان.",
        "content_fa": "جوامع دموکراتیک با چالشی بی‌سابقه از سوی کمپین‌های سازمان‌یافته اطلاعات نادرست مواجه هستند.",
        "authors": ["Miriam Matthews", "William Marcellino"],
        "status": ReportStatus.TRANSLATED,
        "days_ago": 15,
        "tags": ["democracy", "cyber", "security"],
    },
    {
        "source_slug": "rand",
        "title_en": "Urban Planning for Climate Resilience",
        "summary_en": "How cities can adapt infrastructure and policies to withstand increasing climate-related disasters.",
        "content_en": "Cities worldwide face growing risks from climate-related disasters. Rising sea levels, extreme heat events, flooding, and wildfires threaten urban populations and infrastructure. This report examines how cities can build resilience through infrastructure investments, land use planning, and emergency preparedness.",
        "authors": ["Jordan R. Fischbach"],
        "status": ReportStatus.PENDING,
        "days_ago": 6,
        "tags": ["climate", "environment", "us-domestic"],
    },
    {
        "source_slug": "rand",
        "title_en": "Workforce Development in the Age of Automation",
        "summary_en": "Analyzing the impact of automation on labor markets and strategies for reskilling workers.",
        "content_en": "Automation and artificial intelligence are reshaping labor markets at an accelerating pace. This report analyzes which jobs are most at risk, which new opportunities are emerging, and what policies can facilitate a just transition for affected workers.",
        "authors": ["Krishna B. Kumar"],
        "status": ReportStatus.FAILED,
        "days_ago": 11,
        "tags": ["economy", "ai", "education"],
        "error": "Translation API rate limit exceeded",
    },

    # ── Carnegie (5 reports, 3 translated, 1 pending, 1 processing) ──
    {
        "source_slug": "carnegie",
        "title_en": "Russia's War in Ukraine: Lessons for European Security Architecture",
        "summary_en": "Analyzing the strategic consequences of Russia's invasion and their implications for NATO, EU defense, and the European security order.",
        "content_en": "Russia's full-scale invasion of Ukraine in February 2022 shattered the post-Cold War European security order. This report examines the strategic consequences of the conflict and their implications for NATO, EU defense integration, and the broader European security architecture.\n\nWe analyze the military lessons of the conflict, including the role of precision-guided munitions, electronic warfare, drones, and urban combat. The logistical challenges and industrial base requirements of sustained high-intensity warfare have profound implications for Western defense planning.\n\nThe report assesses NATO's adaptation response, including force posture changes, new member accession, and defense spending increases. We evaluate whether these measures are sufficient to deter future Russian aggression and maintain stability on NATO's eastern flank.",
        "title_fa": "جنگ روسیه در اوکراین: درس‌هایی برای معماری امنیت اروپا",
        "summary_fa": "تحلیل پیامدهای استراتژیک تهاجم روسیه و پیامدهای آن برای ناتو، دفاع اتحادیه اروپا و نظم امنیتی اروپا.",
        "content_fa": "تهاجم تمام‌عیار روسیه به اوکراین در فوریه ۲۰۲۲ نظم امنیتی پس از جنگ سرد اروپا را درهم شکست. این گزارش پیامدهای استراتژیک درگیری و تأثیرات آنها بر ناتو، یکپارچه‌سازی دفاعی اتحادیه اروپا و معماری امنیتی گسترده‌تر اروپا را بررسی می‌کند.\n\nما درس‌های نظامی درگیری را تحلیل می‌کنیم، از جمله نقش مهمات هدایت‌شده دقیق، جنگ الکترونیک، پهپادها و جنگ شهری.",
        "authors": ["James Acton", "George Perkovich"],
        "status": ReportStatus.TRANSLATED,
        "days_ago": 4,
        "tags": ["russia", "europe", "military", "security"],
    },
    {
        "source_slug": "carnegie",
        "title_en": "The Future of Nuclear Arms Control After New START",
        "summary_en": "Exploring pathways for nuclear arms reduction in an era of great power competition and treaty erosion.",
        "content_en": "The expiration of New START and the collapse of the INF Treaty have left the nuclear arms control architecture in its most precarious state since the Cold War. This report explores viable pathways for arms reduction and stability in an era of trilateral nuclear competition.\n\nWe examine the prospects for bilateral US-Russia negotiations, the challenge of incorporating China into arms control frameworks, and the potential for new types of agreements covering emerging technologies such as hypersonic weapons and autonomous nuclear delivery systems.",
        "title_fa": "آینده کنترل تسلیحات هسته‌ای پس از پیمان نیو استارت",
        "summary_fa": "بررسی مسیرهایی برای کاهش تسلیحات هسته‌ای در دوره‌ای از رقابت قدرت‌های بزرگ و فرسایش پیمان‌ها.",
        "content_fa": "انقضای پیمان نیو استارت و فروپاشی پیمان آی‌ان‌اف معماری کنترل تسلیحات هسته‌ای را در ناپایدارترین وضعیت خود از زمان جنگ سرد قرار داده است.",
        "authors": ["James Acton"],
        "status": ReportStatus.TRANSLATED,
        "days_ago": 14,
        "tags": ["nuclear", "arms-control", "russia"],
    },
    {
        "source_slug": "carnegie",
        "title_en": "Democratic Backsliding in the Western Balkans",
        "summary_en": "Assessing democratic regression in Serbia, Montenegro, and Bosnia, with policy recommendations for the EU.",
        "content_en": "Democratic governance in the Western Balkans faces growing challenges. Media capture, judicial corruption, and the erosion of electoral integrity threaten the region's European integration prospects. This report assesses the state of democracy in key countries and proposes EU policy responses.",
        "title_fa": "پسرفت دموکراتیک در بالکان غربی",
        "summary_fa": "ارزیابی پسرفت دموکراتیک در صربستان، مونته‌نگرو و بوسنی، با توصیه‌های سیاستی برای اتحادیه اروپا.",
        "content_fa": "حکمرانی دموکراتیک در بالکان غربی با چالش‌های فزاینده‌ای مواجه است.",
        "authors": ["Maha Yahya"],
        "status": ReportStatus.TRANSLATED,
        "days_ago": 18,
        "tags": ["democracy", "europe", "governance"],
    },
    {
        "source_slug": "carnegie",
        "title_en": "India's Strategic Autonomy in a Changing World Order",
        "summary_en": "How India balances relationships with the US, Russia, and China while pursuing an independent foreign policy.",
        "content_en": "India's foreign policy of strategic autonomy is being tested as great power competition intensifies. This report examines how India navigates its relationships with the United States, Russia, and China, and how its choices affect regional and global order.",
        "authors": ["Ashley J. Tellis"],
        "status": ReportStatus.PENDING,
        "days_ago": 5,
        "tags": ["india", "foreign-policy", "asia-pacific"],
    },
    {
        "source_slug": "carnegie",
        "title_en": "The Belt and Road Initiative: Debt Diplomacy or Development?",
        "summary_en": "Evaluating China's Belt and Road Initiative and its impact on developing nations.",
        "content_en": "China's Belt and Road Initiative has invested over $1 trillion in infrastructure projects across Asia, Africa, and Latin America. Critics argue it constitutes debt trap diplomacy, while supporters point to real development outcomes. This report evaluates the evidence.",
        "authors": ["Evan A. Feigenbaum"],
        "status": ReportStatus.PROCESSING,
        "days_ago": 20,
        "tags": ["china", "development", "trade"],
    },

    # ── Chatham House (5 reports, 2 translated, 1 pending, 2 failed) ──
    {
        "source_slug": "chatham-house",
        "title_en": "Energy Transition in the Gulf States: Challenges and Opportunities",
        "summary_en": "How Gulf monarchies are preparing for a post-oil economy through economic diversification, renewable energy, and sovereign wealth strategies.",
        "content_en": "The Gulf Cooperation Council states face a fundamental economic challenge: transitioning from oil-dependent economies to diversified, sustainable economic models. This report examines the strategies adopted by Saudi Arabia, UAE, Qatar, Kuwait, Bahrain, and Oman.\n\nWe analyze Vision 2030 in Saudi Arabia, the UAE's renewable energy investments, and Qatar's knowledge economy initiatives. The report assesses the feasibility of these plans, the political constraints on reform, and the implications for global energy markets.\n\nKey challenges include managing the social contract during fiscal consolidation, developing human capital, and building competitive non-oil sectors. We provide case studies of successful diversification efforts and identify common factors that contribute to successful economic transformation.",
        "title_fa": "گذار انرژی در کشورهای خلیج فارس: چالش‌ها و فرصت‌ها",
        "summary_fa": "چگونه پادشاهی‌های خلیج فارس از طریق تنوع اقتصادی، انرژی تجدیدپذیر و استراتژی‌های صندوق ثروت ملی برای اقتصاد پسانفت آماده می‌شوند.",
        "content_fa": "کشورهای شورای همکاری خلیج فارس با چالشی اقتصادی بنیادین مواجه هستند: گذار از اقتصادهای وابسته به نفت به مدل‌های اقتصادی متنوع و پایدار. این گزارش راهبردهای اتخاذ شده توسط عربستان سعودی، امارات متحده عربی، قطر، کویت، بحرین و عمان را بررسی می‌کند.\n\nما چشم‌انداز ۲۰۳۰ در عربستان سعودی، سرمایه‌گذاری‌های انرژی تجدیدپذیر امارات و ابتکارات اقتصاد دانش‌بنیان قطر را تحلیل می‌کنیم.",
        "authors": ["Valérie Marcel", "Glada Lahn"],
        "status": ReportStatus.TRANSLATED,
        "days_ago": 7,
        "tags": ["gulf-states", "energy", "economy", "middle-east"],
    },
    {
        "source_slug": "chatham-house",
        "title_en": "Global Health Governance After COVID-19",
        "summary_en": "Reforming international health institutions to better prepare for future pandemics.",
        "content_en": "The COVID-19 pandemic revealed critical weaknesses in global health governance. This report proposes reforms to the World Health Organization, pandemic preparedness financing, and international cooperation mechanisms to strengthen response capabilities for future health emergencies.",
        "title_fa": "حکمرانی بهداشت جهانی پس از کووید-۱۹",
        "summary_fa": "اصلاح نهادهای بهداشتی بین‌المللی برای آمادگی بهتر در برابر همه‌گیری‌های آینده.",
        "content_fa": "همه‌گیری کووید-۱۹ نقاط ضعف بحرانی در حکمرانی بهداشت جهانی را آشکار کرد.",
        "authors": ["Robert Yates"],
        "status": ReportStatus.TRANSLATED,
        "days_ago": 13,
        "tags": ["public-health", "governance"],
    },
    {
        "source_slug": "chatham-house",
        "title_en": "Africa's Digital Transformation: Opportunities for Inclusive Growth",
        "summary_en": "Examining how digital technologies can drive economic growth and social inclusion across African nations.",
        "content_en": "Africa is experiencing rapid digital transformation. Mobile banking, e-commerce, and digital government services are reshaping economies across the continent. This report examines the opportunities and challenges of Africa's digital revolution.",
        "authors": ["Alex Vines"],
        "status": ReportStatus.PENDING,
        "days_ago": 9,
        "tags": ["africa", "technology", "development"],
    },
    {
        "source_slug": "chatham-house",
        "title_en": "Arctic Geopolitics: Competition and Cooperation in the High North",
        "summary_en": "Analyzing great power competition in the Arctic as climate change opens new shipping routes and resource access.",
        "content_en": "Climate change is rapidly transforming the Arctic, opening new shipping routes and access to previously inaccessible natural resources. This development has intensified geopolitical competition among Arctic and near-Arctic states.",
        "authors": ["Duncan Depledge"],
        "status": ReportStatus.FAILED,
        "days_ago": 16,
        "tags": ["climate", "security", "russia"],
        "error": "Content extraction failed: paywall detected",
    },
    {
        "source_slug": "chatham-house",
        "title_en": "Migration and Development in the Mediterranean Basin",
        "summary_en": "Policy frameworks for managing migration flows while promoting development in origin countries.",
        "content_en": "Migration across the Mediterranean remains one of Europe's most pressing policy challenges. This report analyzes migration patterns, policy responses, and the development dimensions of mobility in the Mediterranean basin.",
        "authors": ["Chatham House Staff"],
        "status": ReportStatus.FAILED,
        "days_ago": 22,
        "tags": ["migration", "europe", "development"],
        "error": "Translation timeout: content too long",
    },
]


async def seed_demo():
    """Seed the database with demo data."""
    async with get_db() as db:
        # ── Create demo users ──
        print("Creating demo users...")

        for user_data in [
            {
                "email": "demo@thinktank.com",
                "password": "Demo@2024",
                "full_name": "Demo User",
                "role": UserRole.USER,
                "tier": SubscriptionTier.PRO,
                "is_verified": True,
            },
            {
                "email": "admin@thinktank.com",
                "password": "Admin@2024",
                "full_name": "Admin User",
                "role": UserRole.ADMIN,
                "tier": SubscriptionTier.ENTERPRISE,
                "is_verified": True,
            },
        ]:
            result = await db.execute(
                select(User).where(User.email == user_data["email"])
            )
            if result.scalar_one_or_none():
                print(f"  Already exists: {user_data['email']}")
                continue

            user = User(
                email=user_data["email"],
                password_hash=hash_password(user_data["password"]),
                full_name=user_data["full_name"],
                role=user_data["role"],
                subscription_tier=user_data["tier"],
                subscription_status=SubscriptionStatus.ACTIVE,
                is_active=True,
                is_verified=user_data["is_verified"],
                quota_reset_at=datetime.utcnow() + timedelta(days=30),
            )
            db.add(user)
            print(f"  + Created {user_data['email']} ({user_data['role'].value}/{user_data['tier'].value})")

        await db.commit()

        # ── Load source and tag maps ──
        print("\nLoading sources and tags...")

        source_result = await db.execute(select(Source))
        sources = {s.slug: s.id for s in source_result.scalars().all()}
        if not sources:
            print("  ERROR: No sources found. Run seed_sources.py first!")
            return

        tag_result = await db.execute(select(Tag))
        tags = {t.slug: t.id for t in tag_result.scalars().all()}
        if not tags:
            print("  WARNING: No tags found. Run seed_tags.py first!")

        print(f"  Found {len(sources)} sources, {len(tags)} tags")

        # ── Create reports ──
        print("\nCreating demo reports...")
        created_count = 0

        for report_data in DEMO_REPORTS:
            source_slug = report_data["source_slug"]
            source_id = sources.get(source_slug)
            if not source_id:
                print(f"  SKIP: Source '{source_slug}' not found")
                continue

            # Generate a unique URL
            title_slug = report_data["title_en"][:60].lower().replace(" ", "-").replace(":", "")
            original_url = f"https://example.com/{source_slug}/{title_slug}"

            # Check if already exists
            existing = await db.execute(
                select(Report.id).where(Report.original_url == original_url)
            )
            if existing.scalar_one_or_none():
                print(f"  Already exists: {report_data['title_en'][:50]}...")
                continue

            published_at = datetime.utcnow() - timedelta(days=report_data["days_ago"])

            content_en = report_data.get("content_en", "")
            word_count = len(content_en.split()) if content_en else None

            report = Report(
                source_id=source_id,
                original_url=original_url,
                title_en=report_data["title_en"],
                content_en=content_en or None,
                summary_en=report_data.get("summary_en"),
                title_fa=report_data.get("title_fa"),
                content_fa=report_data.get("content_fa"),
                summary_fa=report_data.get("summary_fa"),
                authors=report_data.get("authors"),
                published_at=published_at,
                status=report_data["status"],
                word_count=word_count,
                read_time_minutes=max(1, (word_count or 0) // 200),
                translation_model="gpt-4o" if report_data["status"] == ReportStatus.TRANSLATED else None,
                translation_cost=0.025 if report_data["status"] == ReportStatus.TRANSLATED else None,
                processing_error=report_data.get("error"),
            )
            db.add(report)
            await db.flush()

            # Assign tags
            for tag_slug in report_data.get("tags", []):
                tag_id = tags.get(tag_slug)
                if tag_id:
                    report_tag = ReportTag(
                        report_id=report.id,
                        tag_id=tag_id,
                        confidence=0.95,
                        is_manual=False,
                    )
                    db.add(report_tag)

            created_count += 1
            status_label = report_data["status"].value
            print(f"  + [{status_label:>11}] {report_data['title_en'][:60]}...")

        await db.commit()

        # ── Summary ──
        translated = sum(1 for r in DEMO_REPORTS if r["status"] == ReportStatus.TRANSLATED)
        pending = sum(1 for r in DEMO_REPORTS if r["status"] == ReportStatus.PENDING)
        processing = sum(1 for r in DEMO_REPORTS if r["status"] == ReportStatus.PROCESSING)
        failed = sum(1 for r in DEMO_REPORTS if r["status"] == ReportStatus.FAILED)

        print(f"\nDone! Created {created_count} reports:")
        print(f"  - {translated} translated")
        print(f"  - {pending} pending")
        print(f"  - {processing} processing")
        print(f"  - {failed} failed")
        print(f"\nDemo credentials:")
        print(f"  User:  demo@thinktank.com / Demo@2024")
        print(f"  Admin: admin@thinktank.com / Admin@2024")


if __name__ == "__main__":
    asyncio.run(seed_demo())
