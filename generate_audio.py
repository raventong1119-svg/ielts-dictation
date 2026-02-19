"""
ElevenLabs 批量音频生成脚本
===============================
使用方法：
  1. pip install requests
  2. 填入你的 ElevenLabs API Key（免费注册即可获得）
  3. python generate_audio.py
  4. 生成的 mp3 文件放入 audio/ 文件夹，与 HTML 放在同目录

免费额度：每月 10,000 字符，420条词伙约 3,000 字符，够用 3 个月
"""

import os
import re
import json
import time
import requests
import hashlib

# ─────────────────────────────────────────────
#  ① 填入你的 API Key（在 elevenlabs.io 注册后获取）
# ─────────────────────────────────────────────
API_KEY = "your_api_key_here"

# ─────────────────────────────────────────────
#  ② 选择声音 ID（以下是推荐的自然英音/美音）
#  可在 elevenlabs.io/voice-library 试听更多
# ─────────────────────────────────────────────
VOICE_ID = "21m00Tcm4TlvDq8ikWAM"  # Rachel — 清晰美音，适合教学
# VOICE_ID = "EXAVITQu4vr4xnSDxMaL"  # Bella — 温柔女声
# VOICE_ID = "TxGEqnHWrfWFTfGW9XjX"  # Josh  — 沉稳男声

# ─────────────────────────────────────────────
#  ③ 生成参数
# ─────────────────────────────────────────────
STABILITY       = 0.5   # 0~1，越高越稳定，越低越有感情
SIMILARITY      = 0.85  # 声音相似度
STYLE           = 0.2   # 风格强度（0 最自然）
SPEED           = 0.9   # 语速（0.7~1.2），0.9 略慢，适合听写
OUTPUT_DIR      = "audio"
DELAY_SECONDS   = 0.5   # 每条请求间隔，避免触发限流

# ─────────────────────────────────────────────
#  全部词伙数据
# ─────────────────────────────────────────────
ALL_COLLOCATIONS = {"Traffic (交通)":[{"en":"alleviate traffic congestion","zh":"缓解交通拥堵"},{"en":"ease traffic flow","zh":"疏导交通流"},{"en":"impose congestion charges","zh":"征收拥堵费"},{"en":"upgrade road infrastructure","zh":"升级道路基础设施"},{"en":"commute to work","zh":"通勤上班"},{"en":"stuck in traffic","zh":"堵在路上"},{"en":"implement strict traffic regulations","zh":"实施严格的交通法规"},{"en":"subsidize public transport","zh":"补贴公共交通"},{"en":"violate traffic regulations","zh":"违反交通规则"},{"en":"encourage eco-friendly modes of travel","zh":"鼓励环保出行方式"},{"en":"reduce reliance on private vehicles","zh":"减少对私家车的依赖"},{"en":"pose a threat to pedestrian safety","zh":"对行人安全构成威胁"},{"en":"curb vehicle emissions","zh":"遏制车辆排放"},{"en":"invest in transport infrastructure","zh":"投资交通基建"},{"en":"promote carpooling and cycling","zh":"推广拼车和骑行"},{"en":"deter reckless driving","zh":"震慑鲁莽驾驶"},{"en":"revoke a driving license","zh":"吊销驾照"},{"en":"install speed cameras","zh":"安装测速摄像头"},{"en":"introduce traffic calming measures","zh":"引入交通宁静化措施"},{"en":"ensure road safety","zh":"确保道路安全"},{"en":"cause fatal accidents","zh":"导致致命事故"},{"en":"undergo annual vehicle inspection","zh":"进行年度车辆年检"},{"en":"pay a heavy fine","zh":"支付重罚"},{"en":"mitigate noise pollution","zh":"减轻噪音污染"},{"en":"adopt a car-free lifestyle","zh":"采纳无车生活方式"},{"en":"expand the subway network","zh":"扩建地铁网络"},{"en":"face gridlock during rush hour","zh":"高峰期面临交通瘫痪"},{"en":"subsidize electric vehicle purchases","zh":"补贴电动车购买"},{"en":"optimize traffic signal timing","zh":"优化交通信号时机"},{"en":"prioritize pedestrians and cyclists","zh":"优先考虑行人和骑行者"},{"en":"worsen air quality","zh":"恶化空气质量"},{"en":"encourage the use of mass transit","zh":"鼓励使用公共交通"},{"en":"relieve pressure on the road network","zh":"缓解道路网络压力"},{"en":"discourage private car ownership","zh":"抑制私家车拥有量"},{"en":"promote green commuting","zh":"推广绿色通勤"},{"en":"enhance traffic efficiency","zh":"提高交通效率"},{"en":"install bike lanes","zh":"设置自行车道"},{"en":"reduce carbon footprint","zh":"减少碳足迹"},{"en":"pay tolls","zh":"支付过路费"},{"en":"cause delays and cancellations","zh":"导致延误和取消"},{"en":"be fitted with catalytic converters","zh":"安装催化转化器"},{"en":"improve accessibility for the disabled","zh":"提高残障人士的无障碍出行"},{"en":"launch a road safety campaign","zh":"发起道路安全宣传活动"},{"en":"penalize traffic offenders","zh":"惩罚交通违规者"},{"en":"regulate ride-hailing services","zh":"监管网约车服务"},{"en":"develop autonomous vehicles","zh":"开发自动驾驶车辆"},{"en":"reduce the volume of traffic","zh":"减少车流量"},{"en":"ban cars from city centers","zh":"禁止汽车进入市中心"},{"en":"levy taxes on fuel","zh":"征收燃油税"},{"en":"suffer from road rage","zh":"遭受路怒症困扰"},{"en":"walk or cycle to work","zh":"步行或骑车上班"},{"en":"reduce traffic noise","zh":"减少交通噪音"},{"en":"implement a park-and-ride scheme","zh":"实施停车换乘计划"},{"en":"maintain road surfaces","zh":"维护路面"},{"en":"monitor traffic conditions","zh":"监测交通状况"},{"en":"restrict vehicle movement","zh":"限制车辆通行"}],"Education (教育)":[{"en":"foster critical thinking","zh":"培养批判性思维"},{"en":"acquire knowledge and skills","zh":"获取知识和技能"},{"en":"stifle creativity","zh":"扼杀创造力"},{"en":"tailor teaching methods","zh":"调整教学方法"},{"en":"adopt student-centred approach","zh":"采用以学生为中心的方法"},{"en":"promote holistic development","zh":"促进全面发展"},{"en":"alleviate academic burden","zh":"减轻学业负担"},{"en":"bridge the educational gap","zh":"缩小教育差距"},{"en":"engage in extracurricular activities","zh":"参与课外活动"},{"en":"equip students with skills","zh":"赋予学生技能"},{"en":"pursue higher education","zh":"追求高等教育"},{"en":"cultivate moral values","zh":"培养道德价值观"},{"en":"rote learning and memorisation","zh":"死记硬背"},{"en":"lack of qualified teachers","zh":"缺乏合格教师"},{"en":"ensure equal access to education","zh":"确保平等的受教育机会"},{"en":"shape a child's character","zh":"塑造孩子的性格"},{"en":"cater to individual needs","zh":"迎合个人需求"},{"en":"instill discipline","zh":"灌输纪律"},{"en":"disrupt the learning process","zh":"扰乱学习过程"},{"en":"broaden one's horizons","zh":"开阔眼界"},{"en":"gain a competitive edge","zh":"获得竞争优势"},{"en":"face intense competition","zh":"面临激烈竞争"},{"en":"drop out of school","zh":"辍学"},{"en":"reform the curriculum","zh":"改革课程"},{"en":"assess student performance","zh":"评估学生表现"},{"en":"fall behind in studies","zh":"学习落后"},{"en":"meet the demands of the job market","zh":"满足就业市场的需求"},{"en":"impose corporal punishment","zh":"实施体罚"},{"en":"encourage independent learning","zh":"鼓励自主学习"},{"en":"narrow the achievement gap","zh":"缩小成绩差距"},{"en":"subsidize tuition fees","zh":"补贴学费"},{"en":"attend vocational training","zh":"参加职业培训"},{"en":"apply theory to practice","zh":"将理论应用于实践"},{"en":"enhance employability","zh":"提高就业能力"},{"en":"create a conducive learning environment","zh":"创造有利的学习环境"},{"en":"boost academic performance","zh":"提高学业成绩"},{"en":"develop problem-solving skills","zh":"培养解决问题的能力"},{"en":"take a gap year","zh":"休学一年"},{"en":"participate in group discussions","zh":"参与小组讨论"},{"en":"encourage lifelong learning","zh":"鼓励终身学习"},{"en":"reduce the illiteracy rate","zh":"降低文盲率"},{"en":"implement compulsory education","zh":"实施义务教育"},{"en":"provide financial aid","zh":"提供经济援助"},{"en":"nurture talent","zh":"培养人才"},{"en":"overcome learning difficulties","zh":"克服学习困难"},{"en":"stimulate intellectual curiosity","zh":"激发求知欲"},{"en":"adapt to the digital age","zh":"适应数字时代"},{"en":"promote bilingual education","zh":"推广双语教育"},{"en":"prepare for standardized tests","zh":"准备标准化考试"},{"en":"lack practical experience","zh":"缺乏实践经验"},{"en":"invest in education","zh":"投资教育"},{"en":"encourage peer collaboration","zh":"鼓励同伴合作"},{"en":"address bullying in schools","zh":"解决校园霸凌问题"},{"en":"relieve exam anxiety","zh":"缓解考试焦虑"}],"Environment (环境)":[{"en":"curb carbon emissions","zh":"遏制碳排放"},{"en":"mitigate the effects of climate change","zh":"减轻气候变化的影响"},{"en":"deplete natural resources","zh":"耗尽自然资源"},{"en":"discharge toxic waste","zh":"排放有毒废物"},{"en":"adopt eco-friendly practices","zh":"采取环保做法"},{"en":"promote sustainable development","zh":"促进可持续发展"},{"en":"maintain ecological balance","zh":"维持生态平衡"},{"en":"cause irreversible damage","zh":"造成不可逆转的损害"},{"en":"raise environmental awareness","zh":"提高环保意识"},{"en":"invest in renewable energy","zh":"投资可再生能源"},{"en":"threaten the survival of species","zh":"威胁物种生存"},{"en":"impose stricter environmental regulations","zh":"实施更严格的环保法规"},{"en":"reduce reliance on fossil fuels","zh":"减少对化石燃料的依赖"},{"en":"combat global warming","zh":"抗击全球变暖"},{"en":"transition to a low-carbon economy","zh":"转型为低碳经济"},{"en":"contaminate water supplies","zh":"污染水源"},{"en":"upset the ecosystem","zh":"扰乱生态系统"},{"en":"face extinction","zh":"面临灭绝"},{"en":"preserve natural habitats","zh":"保护自然栖息地"},{"en":"implement waste segregation","zh":"实施垃圾分类"},{"en":"achieve carbon neutrality","zh":"实现碳中和"},{"en":"generate green energy","zh":"生产绿色能源"},{"en":"halt deforestation","zh":"停止砍伐森林"},{"en":"suffer from extreme weather","zh":"遭受极端天气"},{"en":"enforce heavy penalties on polluters","zh":"对污染者实施重罚"},{"en":"introduce a carbon tax","zh":"引入碳税"},{"en":"phase out single-use plastics","zh":"逐步淘汰一次性塑料"},{"en":"tackle soil erosion","zh":"解决水土流失"},{"en":"monitor air quality","zh":"监测空气质量"},{"en":"subsidize green technology","zh":"补贴绿色技术"},{"en":"recycle household waste","zh":"回收家庭垃圾"},{"en":"pollute the atmosphere","zh":"污染大气"},{"en":"destroy coral reefs","zh":"破坏珊瑚礁"},{"en":"protect biodiversity","zh":"保护生物多样性"},{"en":"save energy and water","zh":"节约能源和水"},{"en":"install solar panels","zh":"安装太阳能电池板"},{"en":"ban poaching","zh":"禁止偷猎"},{"en":"clean up oil spills","zh":"清理石油泄漏"},{"en":"promote organic farming","zh":"推广有机农业"},{"en":"reduce the use of pesticides","zh":"减少农药使用"},{"en":"threaten the food chain","zh":"威胁食物链"},{"en":"release greenhouse gases","zh":"释放温室气体"},{"en":"adapt to climate change","zh":"适应气候变化"},{"en":"encourage biodegradable packaging","zh":"鼓励可降解包装"},{"en":"reduce landfill waste","zh":"减少填埋垃圾"},{"en":"participate in conservation projects","zh":"参与保护项目"},{"en":"preserve rainforests","zh":"保护雨林"},{"en":"minimize environmental impact","zh":"最小化环境影响"},{"en":"develop alternative energy sources","zh":"开发替代能源"},{"en":"restore damaged ecosystems","zh":"修复受损的生态系统"},{"en":"prevent desertification","zh":"防止沙漠化"},{"en":"conserve marine life","zh":"保护海洋生物"},{"en":"promote responsible tourism","zh":"推广负责任的旅游"},{"en":"increase energy efficiency","zh":"提高能源效率"}],"Technology (科技)":[{"en":"advance technology","zh":"推动技术进步"},{"en":"replace manual labor","zh":"取代体力劳动"},{"en":"boost productivity and efficiency","zh":"提高生产力和效率"},{"en":"facilitate communication","zh":"促进沟通"},{"en":"invade privacy","zh":"侵犯隐私"},{"en":"prone to cyber attacks","zh":"容易受到网络攻击"},{"en":"stay connected","zh":"保持联系"},{"en":"be overly reliant on technology","zh":"过度依赖技术"},{"en":"technological breakthrough","zh":"技术突破"},{"en":"digital literacy","zh":"数字素养"},{"en":"reduce human interaction","zh":"减少人际互动"},{"en":"pose a threat to data security","zh":"对数据安全构成威胁"},{"en":"revolutionize the way we live","zh":"彻底改变我们的生活方式"},{"en":"harness the potential of AI","zh":"利用人工智能的潜力"},{"en":"bridge the digital divide","zh":"缩小数字鸿沟"},{"en":"streamline the workflow","zh":"简化工作流程"},{"en":"automate repetitive tasks","zh":"自动化重复性任务"},{"en":"fall victim to identity theft","zh":"成为身份盗窃的受害者"},{"en":"disseminate information rapidly","zh":"迅速传播信息"},{"en":"access information instantly","zh":"即时获取信息"},{"en":"store data in the cloud","zh":"在云端存储数据"},{"en":"enhance user experience","zh":"提升用户体验"},{"en":"embrace technological innovation","zh":"拥抱技术创新"},{"en":"become obsolete","zh":"变得过时"},{"en":"protect intellectual property","zh":"保护知识产权"},{"en":"foster innovation","zh":"培养创新"},{"en":"cause unemployment","zh":"导致失业"},{"en":"transform the healthcare industry","zh":"改变医疗行业"},{"en":"navigate the internet safely","zh":"安全浏览互联网"},{"en":"regulate big tech companies","zh":"监管大型科技公司"},{"en":"lead to a sedentary lifestyle","zh":"导致久坐的生活方式"},{"en":"cause eye strain","zh":"造成眼疲劳"},{"en":"install antivirus software","zh":"安装杀毒软件"},{"en":"back up data","zh":"备份数据"},{"en":"connect with people worldwide","zh":"与世界各地的人联系"},{"en":"develop critical thinking skills","zh":"培养批判性思维"},{"en":"verify information sources","zh":"核实信息来源"},{"en":"become addicted to social media","zh":"对社交媒体上瘾"},{"en":"lose social skills","zh":"丧失社交技能"},{"en":"violate copyright laws","zh":"违反版权法"},{"en":"improve the quality of life","zh":"提高生活质量"},{"en":"make life more convenient","zh":"让生活更便利"},{"en":"drive economic growth","zh":"推动经济增长"},{"en":"create new industries","zh":"创造新产业"},{"en":"compromise national security","zh":"危害国家安全"},{"en":"hack into a system","zh":"入侵系统"},{"en":"filter inappropriate content","zh":"过滤不当内容"},{"en":"encrypt data","zh":"加密数据"},{"en":"adapt to technological changes","zh":"适应技术变革"},{"en":"conduct online transactions","zh":"进行在线交易"},{"en":"share personal information","zh":"分享个人信息"},{"en":"suffer from cyberbullying","zh":"遭受网络霸凌"}],"Society (社会)":[{"en":"bridge the wealth gap","zh":"缩小贫富差距"},{"en":"commit a crime","zh":"犯罪"},{"en":"rehabilitate offenders","zh":"改造罪犯"},{"en":"act as a deterrent to crime","zh":"对犯罪起威慑作用"},{"en":"instill moral values","zh":"灌输道德价值观"},{"en":"address social inequality","zh":"解决社会不平等"},{"en":"preserve cultural heritage","zh":"保护文化遗产"},{"en":"provide social welfare","zh":"提供社会福利"},{"en":"promote gender equality","zh":"促进性别平等"},{"en":"strengthen community cohesion","zh":"增强社区凝聚力"},{"en":"combat juvenile delinquency","zh":"打击青少年犯罪"},{"en":"ensure social stability","zh":"确保社会稳定"},{"en":"face an aging population","zh":"面临人口老龄化"},{"en":"protect the rights of minorities","zh":"保护少数群体权利"},{"en":"reintegrate into society","zh":"重新融入社会"},{"en":"reduce the recidivism rate","zh":"降低再犯率"},{"en":"enforce the law","zh":"执法"},{"en":"serve a prison sentence","zh":"服刑"},{"en":"break the law","zh":"违法"},{"en":"improve the standard of living","zh":"提高生活水平"},{"en":"suffer from poverty","zh":"遭受贫困"},{"en":"promote social mobility","zh":"促进社会流动"},{"en":"discriminate against minorities","zh":"歧视少数群体"},{"en":"respect cultural diversity","zh":"尊重文化多样性"},{"en":"adapt to a new culture","zh":"适应新文化"},{"en":"lose one's cultural identity","zh":"失去文化认同"},{"en":"provide affordable housing","zh":"提供经济适用房"},{"en":"alleviate the burden on families","zh":"减轻家庭负担"},{"en":"combat domestic violence","zh":"打击家庭暴力"},{"en":"uphold justice","zh":"维护正义"},{"en":"support the disadvantaged","zh":"支持弱势群体"},{"en":"encourage volunteering","zh":"鼓励志愿服务"},{"en":"participate in community service","zh":"参加社区服务"},{"en":"break the cycle of poverty","zh":"打破贫困循环"},{"en":"face peer pressure","zh":"面临同伴压力"},{"en":"prevent crime","zh":"预防犯罪"},{"en":"investigate a crime","zh":"调查犯罪"},{"en":"impose a heavy fine","zh":"处以重罚"},{"en":"raise the retirement age","zh":"提高退休年龄"},{"en":"care for the elderly","zh":"照顾老人"},{"en":"experience culture shock","zh":"经历文化冲击"},{"en":"maintain law and order","zh":"维持治安"},{"en":"violate human rights","zh":"侵犯人权"},{"en":"ensure equal opportunities","zh":"确保机会均等"},{"en":"narrow the gender gap","zh":"缩小性别差距"},{"en":"balance work and life","zh":"平衡工作和生活"},{"en":"subsidize childcare","zh":"补贴儿童保育"},{"en":"preserve traditional customs","zh":"保护传统习俗"},{"en":"promote social inclusion","zh":"促进社会包容"},{"en":"reduce youth unemployment","zh":"降低青年失业率"},{"en":"improve public facilities","zh":"改善公共设施"},{"en":"revitalize rural areas","zh":"振兴农村地区"},{"en":"manage population growth","zh":"管理人口增长"}],"Health (健康)":[{"en":"lead a sedentary lifestyle","zh":"过着久坐不动的生活"},{"en":"maintain a balanced diet","zh":"保持均衡饮食"},{"en":"be prone to obesity","zh":"容易肥胖"},{"en":"alleviate the burden on healthcare","zh":"减轻医疗系统负担"},{"en":"boost the immune system","zh":"增强免疫系统"},{"en":"promote physical well-being","zh":"促进身体健康"},{"en":"improve life expectancy","zh":"提高预期寿命"},{"en":"take preventive measures","zh":"采取预防措施"},{"en":"curb the spread of diseases","zh":"遏制疾病传播"},{"en":"suffer from chronic diseases","zh":"患有慢性病"},{"en":"raise public health awareness","zh":"提高公共卫生意识"},{"en":"address mental health issues","zh":"解决心理健康问题"},{"en":"implement vaccination programs","zh":"实施疫苗接种计划"},{"en":"reduce screen time","zh":"减少屏幕时间"},{"en":"ensure access to medical services","zh":"确保医疗服务的可及性"},{"en":"contract a virus or disease","zh":"感染病毒或疾病"},{"en":"undergo surgery","zh":"接受手术"},{"en":"prescribe medication","zh":"开药"},{"en":"diagnose an illness","zh":"诊断疾病"},{"en":"recover from an illness","zh":"康复"},{"en":"develop healthy eating habits","zh":"养成健康饮食习惯"},{"en":"engage in regular exercise","zh":"进行规律运动"},{"en":"pose a health risk","zh":"构成健康风险"},{"en":"strain the medical system","zh":"使医疗系统不堪重负"},{"en":"invest in medical research","zh":"投资医学研究"},{"en":"eradicate a disease","zh":"根除一种疾病"},{"en":"provide palliative care","zh":"提供姑息治疗"},{"en":"monitor one's health","zh":"监测健康状况"},{"en":"quit smoking","zh":"戒烟"},{"en":"reduce stress levels","zh":"降低压力水平"},{"en":"cause high blood pressure","zh":"导致高血压"},{"en":"improve sleep quality","zh":"改善睡眠质量"},{"en":"avoid processed food","zh":"避免加工食品"},{"en":"conduct clinical trials","zh":"进行临床试验"},{"en":"receive medical treatment","zh":"接受医疗治疗"},{"en":"donate blood and organs","zh":"献血和捐献器官"},{"en":"promote hygiene practices","zh":"推广卫生习惯"},{"en":"tackle the obesity epidemic","zh":"解决肥胖流行病"},{"en":"provide universal healthcare","zh":"提供全民医保"},{"en":"subsidize prescription drugs","zh":"补贴处方药"},{"en":"seek medical advice","zh":"寻求医疗建议"},{"en":"build stamina and strength","zh":"增强耐力和力量"},{"en":"cause respiratory problems","zh":"导致呼吸道问题"},{"en":"lead to premature death","zh":"导致过早死亡"},{"en":"suffer from malnutrition","zh":"遭受营养不良"},{"en":"practice mindfulness","zh":"练习正念"},{"en":"reduce sugar intake","zh":"减少糖分摄入"},{"en":"wear protective gear","zh":"穿戴防护装备"},{"en":"disinfect surfaces","zh":"消毒表面"},{"en":"contain an outbreak","zh":"控制疫情爆发"}],"Tourism (旅游)":[{"en":"boost the local economy","zh":"促进当地经济"},{"en":"promote cultural exchange","zh":"促进文化交流"},{"en":"generate revenue","zh":"创造收入"},{"en":"cause environmental degradation","zh":"造成环境退化"},{"en":"lead to commodification of culture","zh":"导致文化商品化"},{"en":"preserve historical sites","zh":"保护历史遗迹"},{"en":"respect local customs","zh":"尊重当地风俗"},{"en":"experience culture shock","zh":"经历文化冲击"},{"en":"broaden one's horizons","zh":"开阔眼界"},{"en":"influx of tourists","zh":"游客涌入"},{"en":"off the beaten track","zh":"人迹罕至"},{"en":"damage local infrastructure","zh":"破坏当地基础设施"},{"en":"create job opportunities","zh":"创造就业机会"},{"en":"overcrowded tourist attractions","zh":"拥挤的旅游景点"},{"en":"sustainable tourism practices","zh":"可持续旅游实践"},{"en":"attract foreign investment","zh":"吸引外资"},{"en":"disturb local residents","zh":"打扰当地居民"},{"en":"increase the cost of living","zh":"增加生活成本"},{"en":"destroy natural habitats","zh":"破坏自然栖息地"},{"en":"foster mutual understanding","zh":"促进相互理解"},{"en":"impose a tourist tax","zh":"征收旅游税"},{"en":"limit visitor numbers","zh":"限制游客数量"},{"en":"book accommodation in advance","zh":"提前预订住宿"},{"en":"explore local cuisine","zh":"探索当地美食"},{"en":"buy souvenirs","zh":"购买纪念品"},{"en":"suffer from seasonal overcrowding","zh":"遭受季节性过度拥挤"},{"en":"maintain cultural identity","zh":"维持文化认同"},{"en":"rely heavily on tourism","zh":"过度依赖旅游业"},{"en":"revitalize traditional crafts","zh":"振兴传统工艺"},{"en":"improve local infrastructure","zh":"改善当地基础设施"},{"en":"take a guided tour","zh":"参加导游团"},{"en":"visit landmarks","zh":"参观地标"},{"en":"learn about local history","zh":"了解当地历史"},{"en":"break down language barriers","zh":"打破语言障碍"},{"en":"cause noise and air pollution","zh":"造成噪音和空气污染"},{"en":"promote eco-tourism","zh":"推广生态旅游"},{"en":"support local businesses","zh":"支持当地企业"},{"en":"travel on a budget","zh":"预算旅行"},{"en":"experience authentic culture","zh":"体验地道文化"},{"en":"avoid tourist traps","zh":"避开游客陷阱"},{"en":"disrespect sacred sites","zh":"不尊重圣地"},{"en":"create a carbon footprint","zh":"产生碳足迹"},{"en":"enrich one's life","zh":"丰富生活"},{"en":"provide employment","zh":"提供就业"},{"en":"cause traffic congestion","zh":"导致交通拥堵"},{"en":"implement visa-free policies","zh":"实施免签政策"},{"en":"launch a marketing campaign","zh":"发起营销活动"},{"en":"ensure tourist safety","zh":"确保游客安全"},{"en":"regulate the tourism industry","zh":"监管旅游业"},{"en":"adapt to local etiquette","zh":"适应当地礼仪"}],"Media (媒体)":[{"en":"disseminate information","zh":"传播信息"},{"en":"sway public opinion","zh":"左右公众舆论"},{"en":"censor content","zh":"审查内容"},{"en":"invade privacy","zh":"侵犯隐私"},{"en":"promote consumerism","zh":"助长消费主义"},{"en":"impose censorship","zh":"实施审查制度"},{"en":"shape public perception","zh":"塑造公众认知"},{"en":"verify sources","zh":"核实来源"},{"en":"go viral","zh":"病毒式传播"},{"en":"expose scandals","zh":"曝光丑闻"},{"en":"distort the truth","zh":"歪曲事实"},{"en":"launch an advertising campaign","zh":"发起广告活动"},{"en":"incite hatred and violence","zh":"煽动仇恨和暴力"},{"en":"regulate media content","zh":"监管媒体内容"},{"en":"fall victim to cyber fraud","zh":"成为网络诈骗的受害者"},{"en":"set a trend","zh":"引领潮流"},{"en":"broadcast live","zh":"直播"},{"en":"protect freedom of speech","zh":"保护言论自由"},{"en":"subscribe to a channel","zh":"订阅频道"},{"en":"post online","zh":"在线发布"},{"en":"block a user","zh":"拉黑用户"},{"en":"check the facts","zh":"核实事实"},{"en":"manipulate images","zh":"篡改图片"},{"en":"attract a large audience","zh":"吸引大量受众"},{"en":"cover breaking news","zh":"报道突发新闻"},{"en":"damage one's reputation","zh":"损害名誉"},{"en":"provide unbiased reporting","zh":"提供公正报道"},{"en":"raise public awareness","zh":"提高公众意识"},{"en":"rely on social media for news","zh":"依赖社交媒体获取新闻"},{"en":"limit screen time","zh":"限制屏幕时间"},{"en":"target a specific audience","zh":"针对特定受众"},{"en":"promote a product","zh":"推广产品"},{"en":"create original content","zh":"创作原创内容"},{"en":"infringe on copyright","zh":"侵犯版权"},{"en":"monitor online activity","zh":"监控在线活动"},{"en":"uphold journalistic ethics","zh":"维护新闻伦理"},{"en":"engage with followers","zh":"与粉丝互动"},{"en":"filter out fake news","zh":"过滤假新闻"},{"en":"stream a movie or show","zh":"流媒体播放电影或节目"},{"en":"cause public panic","zh":"引发公众恐慌"},{"en":"mislead the public","zh":"误导公众"},{"en":"ban harmful content","zh":"禁止有害内容"},{"en":"express one's views freely","zh":"自由表达观点"},{"en":"maintain objectivity","zh":"保持客观"},{"en":"report an incident","zh":"报道事件"},{"en":"follow a celebrity","zh":"关注名人"},{"en":"download an app","zh":"下载应用"},{"en":"stay up-to-date with current affairs","zh":"了解时事"},{"en":"click on a link","zh":"点击链接"},{"en":"share a post","zh":"分享帖子"}]}

def clean_text(text):
    """清理文本，去掉斜杠变体，只保留主要版本"""
    text = re.sub(r'\s*/\s*.*', '', text)   # 去掉 / 后面的内容
    text = re.sub(r'\(.*?\)', '', text)      # 去掉括号内容
    return text.strip()

def make_filename(text):
    """生成安全的文件名：取md5前8位"""
    return hashlib.md5(text.encode()).hexdigest()[:8]

def generate_audio(text, filepath):
    """调用 ElevenLabs API 生成单条音频"""
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE_ID}"
    headers = {
        "xi-api-key": API_KEY,
        "Content-Type": "application/json",
    }
    payload = {
        "text": text,
        "model_id": "eleven_turbo_v2",   # 速度快，质量好
        "voice_settings": {
            "stability": STABILITY,
            "similarity_boost": SIMILARITY,
            "style": STYLE,
            "use_speaker_boost": True,
            "speed": SPEED,
        }
    }
    resp = requests.post(url, json=payload, headers=headers)
    if resp.status_code == 200:
        with open(filepath, "wb") as f:
            f.write(resp.content)
        return True
    else:
        print(f"  ❌ API错误 {resp.status_code}: {resp.text[:200]}")
        return False

def main():
    if API_KEY == "your_api_key_here":
        print("⚠️  请先填入你的 ElevenLabs API Key！")
        print("   注册地址：https://elevenlabs.io/sign-up（免费）")
        return

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # 生成映射表（文本 → 文件名），供 HTML 使用
    mapping = {}
    total = sum(len(v) for v in ALL_COLLOCATIONS.values())
    done = 0
    skipped = 0
    failed = 0

    print(f"🎙️  开始生成音频，共 {total} 条词伙\n")

    for topic, items in ALL_COLLOCATIONS.items():
        print(f"📂 {topic}")
        for item in items:
            raw_en = item["en"]
            clean = clean_text(raw_en)
            fname = make_filename(raw_en) + ".mp3"
            fpath = os.path.join(OUTPUT_DIR, fname)
            mapping[raw_en] = fname

            if os.path.exists(fpath):
                print(f"  ⏭  已存在，跳过：{clean[:50]}")
                skipped += 1
                done += 1
                continue

            print(f"  🔊 生成中：{clean[:60]}")
            ok = generate_audio(clean, fpath)
            if ok:
                done += 1
                print(f"  ✅ [{done}/{total}] {fname}")
            else:
                failed += 1

            time.sleep(DELAY_SECONDS)

    # 保存映射表
    mapping_path = os.path.join(OUTPUT_DIR, "mapping.json")
    with open(mapping_path, "w", encoding="utf-8") as f:
        json.dump(mapping, f, ensure_ascii=False, indent=2)

    print(f"\n{'='*50}")
    print(f"✅ 完成！成功 {done - failed}，跳过 {skipped}，失败 {failed}")
    print(f"📁 音频文件保存在：./{OUTPUT_DIR}/")
    print(f"📋 映射表已保存：{mapping_path}")
    print(f"\n📌 下一步：")
    print(f"   将 audio/ 文件夹和 mapping.json 放到 HTML 同目录")
    print(f"   在 HTML 中启用 USE_LOCAL_AUDIO = true 即可")

if __name__ == "__main__":
    main()
