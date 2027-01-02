# Who Benefits When We Solve a Problem With AI?

How one person’s discovery can widen another’s choices in an age of personal AI agents

Flood forecasters in Czechia added a line to a chart they consult every day. It showed how much water Google’s AI expected to flow down a river. Yet for today and tomorrow, the Czech Hydrometeorological Institute’s own model gave a better forecast [1,2,3].

Why bother with the second line? Imagine a day when the two curves swing wide apart. What might one model know about the river that the other has missed?

The Czech model drew on the latest measurements of river flow and even the schedule of releases from reservoirs. The Google model in that comparison had learned how rivers around the world respond to rainfall. It could make predictions even for rivers with few local records. At the Czech gauging stations in the study, the two models did about equally well at predicting the flow a week ahead [2,3].

Across the Atlantic, forecasters in Uruguay also began bringing Google’s predictions into the same software the Czech team used [1,2]. How much a river rises after a downpour depends on where you are. What, then, could forecasters on opposite sides of the ocean share?

A similar question comes up when a colleague releases a program that does just the analysis you need. You admire the work. Still, your finger hovers over the download button. In the half day you might spend getting your data into the right format, couldn’t your own agent add the feature to a tool you already use?

Now picture yourself releasing the program. **If a colleague can use their own AI tomorrow to do what I did today, what can they gain from my research?**

## Why write to the author of a paper?

You’re trying to reproduce a graph in a paper. Your curve lies neatly on top of the published one except for a single stretch. After running the calculation several times, you write to the author. “Did you use the same assumption here, too?” Sometimes a brief reply clears up a misunderstanding. Sometimes you’ve found an exception that escaped the author as well, and the two of you end up working on the problem together.

In December 2026, Robert Garisto and Rafael M. Fernandes, editors of *Physical Review Letters* (PRL), wrote an editorial about how to select papers in the age of generative AI. They began with the importance of communication in science. A paper can spark an idea in a reader’s mind and turn two people working separately into collaborators [4].

If an AI can suggest ideas and do the calculations, could it qualify as an author? The editors ask us to consider what happens when a reader challenges a result or proposes a joint project. Could we invite that particular model, with the whole conversation and working environment intact, to join the discussion? The American Physical Society reserves authorship for people who can take credit and answer for the work. In a separate section, authors must explain how they used AI, what direction they gave it and how they checked the results [4].

Try adding one line to a research update. “We finished the calculation with AI.” Then add, “We found the conditions under which the predictions of the two models first diverge.” The first sentence makes me wonder how long the calculation took. The second gets me thinking about an experiment I could run to tell the models apart.

How, then, should the journal judge a result obtained with AI? Garisto and Fernandes draw attention to the verbs in PRL’s criteria. A paper might **open** a new field or **make a decisive contribution** to solving a major problem. In each case, the paper is the subject of the sentence. The editors want to know what the next researcher will be able to do because this paper exists [4,5].

The criteria stand. The editors welcome submissions that draw extensively on generative AI. But in fields where AI has greatly accelerated research, a feat that used to be difficult may now fall short of the mark. An easy proof, in turn, could earn its place in the journal if it gives other scientists a tool they will use for years or a fresh way to think about an important problem [4].

> The editorial closes on a mountaintop. A road now runs all the way to the summit. From there, someone spots a route along a distant ridge that others have overlooked and passes the word along. If those directions help another climber reach a different peak, how much does it matter that the first person drove to the top [4]?

## A hard problem that starts with four dots

A route like that opened up in mathematics the previous May. Imagine building the square in Figure 1 from four rods, each one unit long, hinged at the corners. Four pairs of corners lie exactly one unit apart. Hold the bottom rod still and push the top one sideways to form a rhombus. At just the right angle, you gain another pair.

[[geometry]]

When the acute angle reaches 60 degrees, the short diagonal is also one unit long. Now try a hundred points on a flat surface, or ten thousand, or as many as you please. For a given number of points, what is the largest number of pairs you can place exactly one unit apart? Paul Erdős posed this *unit distance problem* in 1946 [6,7].

For very large numbers of points, a square grid with carefully chosen spacing does remarkably well. For decades, mathematicians suspected that even in the best possible arrangement, the number of pairs would grow scarcely faster than on the grid. In May 2026, OpenAI announced that one of its internal models had found arrangements that overturned that conjecture. To place points on a flat surface, the model had drawn on deep results in algebraic number theory, a field that studies how familiar arithmetic works in more exotic number systems [6,7].

Nine outside mathematicians, including Noga Alon, checked the argument and wrote a shorter version. They also traced the surprising appearance of number theory in the proof back to earlier work [6,8].

One of the nine, Will Sawin, posted a separate paper on the day of OpenAI’s announcement. The original proof established that the count could grow faster than expected. Sawin gave an explicit lower bound on that growth rate. Anyone with a new arrangement now had a target to beat [9].

[[math-note]]

In working out why the AI’s argument held, mathematicians found a way to strengthen it. Follow the argument back through the literature and you meet number theorists who may never have had this problem in mind. **The model that found the counterexample was internal to OpenAI. The published proof gave even those who couldn’t use the model a place to start their own research.**

## What did my agent learn from me yesterday?

A mathematician can leave a proof in a paper. Where do we leave the things we figure out with an agent in the course of an ordinary day? In hours of conversation, the line a colleague would most appreciate might be the one where we corrected the agent.

Take a case from OpenAI’s account of its in-house data agent. To identify participants in a particular experiment, the agent looked for roughly matching names. Finding the right group required an exact match to the text label the experiment’s designers had chosen. When a user corrects a mistake like this, the agent asks whether to save the lesson for next time. It keeps personal notes separate from those shared across the organization [10].

What takes one person a moment to correct might take a colleague days to discover. The people who designed an experiment may have agreed among themselves which entries belong together. Even a table with millions of rows can leave that agreement unspoken.

Some development teams at SAP have built a way for one person’s working notes to reach a colleague’s agent. A contributor reviews changes to a project’s notes and decides what to share. The system turns approved material into searchable questions and answers, complete with examples and caveats. People and agents working on other projects can retrieve an entry and leave feedback [11].

By July 2026 the system had processed 900 contributions. Of these, 483 yielded at least one shared entry. One figure I wanted to see was missing from the tally. **How often did developers avoid repeating a mistake because they had found one of those entries?** The authors say they still have to measure how much the notes help in practice [11].

If my mistakes are to help my colleagues, I need some say over how far the record travels. I may be happy to share a better way to analyze an experiment. The conversation that led me there may also contain unpublished research plans or someone else’s private concerns. I’m more likely to share the next lesson if I can choose what goes out and correct it later.

A shared memory can spread bad advice, too. Which corrections should make it in? The SkillClaw team simulated six days of work with eight people using agents. Each night, the system used the day’s failures to draft new instructions. Only changes that beat the previous instructions on test tasks went into use the next day. A rule to check that a file exists before trying to read it passed the test. The system held back a proposal to search the enclosing folder for a missing file [12].

The harder case is a good rule from yesterday that clouds today’s judgment. If the question has shifted ever so slightly and the answer still looks plausible, who will notice the mistake?

## The right list for the wrong question

Imagine a variation on the experiment in OpenAI’s account. The twelve people and the device records in Figure 2 are fictional.

You’ve selected a group of people to try a new feature. A colleague looks at the list and asks, “How many of them opened the screen with the new feature at least once?” Your agent has followed yesterday’s instructions and identified exactly who was assigned to the experiment. Did everyone who had the opportunity open that screen?

[[memory]]

Should you replace yesterday’s rule with “Count only people who opened the screen”? Suppose you randomly assigned people to two groups and offered the feature to one group. To measure how the offer changed their habits, you’d want to compare the two groups as originally assigned, including anyone who never opened that screen. Those who did may already have been the most frequent users of the service.

Combine the computer and phone logs in Figure 2 and another detail emerges. One person, D, opened the screen on both devices. You and your colleague can leave a small test for the next analysis. Count seven people on computers, three on phones and one on both. Of the twelve people assigned, nine appear in the combined logs. Record who spotted each error and why this count works. Each letter identifies the same person on both devices.

The next time you ask your agent how many people took part in the experiment, it can ask **whether you mean everyone assigned to the experiment or everyone with a recorded screen opening.** Your colleague’s agent has a test to catch double counting. And the two of you have a question to investigate. Did an opportunity open to twelve people reach only nine? Or are three people missing from the records?

[[example]]

## What your colleague gives you in return

In 1977, organizational theorist Chris Argyris described two ways to learn from a gap between a goal and a result. We can adjust what we do to meet the goal. We can also question the assumptions that led us to set that goal in the first place. He called the second approach *double-loop learning* [13]. In the first loop, we learned how to get the list right. In the second, we asked whether that list could tell us what effect the new feature had.

You can set up your own way to keep learning like this. Pick one moment in a long conversation when you changed your mind. Record why, and when the lesson applies. The next time a similar task comes up, have your agent retrieve the note and check it against a small example. You can give a colleague a fictional example that reproduces the error, along with its source, while keeping the original data private.

What could a shared workspace add? Suppose your colleague writes back, “At our company, the same person gets a different identifier on each device.” You can still count seven and three, but you can no longer tell how many people appear on both lists. The count could be as low as seven if all three phone users also used computers, or as high as ten if nobody used both. Your precise answer has become a range.

Imagine keeping the two examples side by side, crediting the person who spotted where the assumption breaks down and alerting everyone who took a copy of the first example. Next time, your own agent could ask how the identifiers were assigned before it adds anything up. **You gave your colleague a way to count. Your colleague gave you a way to tell when you can trust the count.**

Even without retraining the underlying model, our different experiences can change which records our agents consult first and which hypotheses they test. One person learns to look for gaps in the data whenever users switch devices. Another wonders why certain people keep missing out on new features. Between them they can ask a question that might have occurred to neither alone. Has the gap in access really narrowed, or have we changed the way we count people?

To find out how much a shared note helps, try trading problems with a colleague. Each of you knows a trap in your own data. Make up a fresh example for the other person, keeping the answer to yourself. See how far the same agent gets with and without the other person’s note. Count how often someone has to step in. If a better question emerges, write that down, too.

> **A note for the next project**
>
> When asked how many people use a feature, check where you can identify the same person across records. Where you can’t, show how much the answer could vary.

## What forecasters across the Atlantic could share

What if putting a colleague’s example to work in your own software takes days? Back at the Czech forecasting desk, the two curves were part of a larger experiment. The World Meteorological Organization and Google worked with national water agencies in Czechia, Uruguay, Viet Nam and Nigeria to find out how a model trained on rivers around the world might help local forecasters. Before the teams could compare predictions, they had to match up file formats, gauge locations and the boundaries of the land draining into each stretch of river. By the researchers’ account, that work took longer than the modeling itself [2,3].

The river flow records those countries contributed helped at sites with few observations, too. For the test in Figure 3, the researchers withheld flow records from selected stations during training, then tried to predict the flow there. They scored how closely the predictions matched observations using a measure called Kling–Gupta efficiency (KGE). If we set the gain in that score from including a station’s own records at 100, the gain from adding records from elsewhere on the same river network comes to 72 [2].

[[hydrology]]

An observation can help a neighbor on the same river. A way of working with the data can help a forecaster an ocean away. Drawing on the Czech institute’s prototype, the Dutch research institute Deltares added a way to import Google’s forecasts straight into its Delft-FEWS forecasting software. In October 2026, Deltares credited Jakub Krejčí and Jan Daňhelka for sharing what the Czech team learned from the prototype. Erik Pelgrim led the effort to turn the idea into a standard feature [1].

Uruguay’s National Water Directorate began using Google’s forecasts in the same software. Agencies also wanted models they could inspect and run locally. Their requests helped persuade Google to release its hydrology modeling tools. And Google and the Czech institute worked together to contribute Czech river flow records to an international open dataset [2].

Remember that hesitation over the download button? The feature that grew out of the Czech prototype let forecasters compare a new prediction with local observations on a familiar screen. If the curves diverge, a forecaster might start by checking the schedule of reservoir releases. **Making a new forecast easier to bring up on screen left more room for the judgment of someone who had watched that river for years.**

Access still varies. People can download Google’s modeling tools, but importing live forecasts requires separate access to Google’s data service. Running a model locally takes staff and time to learn how to maintain it [1,2]. How far has this democratized research? We might ask who can see the results, who can check them against their own records and who has a say in correcting them.

## Before the waters rise

Once a forecast reaches someone’s desk, how far does it still have to travel to reach a house by the river? In a separate study in the Indian state of Bihar, researchers surveyed households to find out [14,15].

Think back to the twelve people in our experiment. Here, too, we need two lists. Which households lived in an area covered by a forecast? Which actually received a warning? In communities that relied on the usual warning channels, forecasts covered more than 90% of households. More than 90% owned a smartphone. Yet in a typical monsoon season, only 35% reported receiving even one warning [14,15].

Government alerts went to officials and the media. Google’s notifications reached Android phones with location services turned on, a setting many local smartphone owners left off [15].

From 2022 to 2025 the researchers followed 5,582 households through four monsoon seasons. They randomly divided 319 local government units, called *gram panchayats*, into two groups. In each of 160 panchayats, they trained two or three residents and paid them a small monthly stipend. These messengers monitored government and Google forecasts and relayed flood warnings unchanged by loudspeaker, flags, text message and WhatsApp. The remaining 159 relied on existing channels. The two groups in Figure 4 had the same forecasts and different ways of delivering them [14,15].

[[bihar]]

Where local messengers worked, about 44% of households received at least one warning. More families stocked up on food, set out sandbags and dug drainage channels ahead of time. In a September 2026 policy brief, the researchers reported what happened **in villages that flooded severely**. In those villages, the share of households hit by indoor flooding was 13 percentage points lower where messengers worked than where they didn’t. The share going hungry was 7 percentage points lower [14,15].

One short passage in the report gives me pause. Families paid for these preparations themselves [15]. Imagine gaining half a day before the water rises. What is that half day worth to someone who can take time off work? What is it worth to someone who needs the day’s wages to buy supper? Even in places with messengers, about 38% of households lived through a flood without a single warning [15]. If you were planning the next survey, whose door would you knock on first?

## The choices one person gains

In 1990, the United Nations Development Programme published its first *Human Development Report*. It proposed judging a society’s progress by how much it expands the choices people have [16]. Seen in that light, the question in Bihar is who gained time to act. In the comparison areas, 11% of households received a warning before the floodwater reached their homes. In areas with messengers, the figure was 14% [15]. Behind that difference was the work of people who watched for warnings and got word to their neighbors.

The editors of PRL are looking for work that will shape the course of physics for years. I’ve taken their question a step further, into people’s daily lives. When we measure the value of research in time, we tend to look backward. How many years would this have taken before? How many hours did AI save? **Who got those hours, and what could they do with them?**

It is hard to weigh a meal and a theorem on the same scale. A discovery can intrigue a handful of people for years and then redirect a field a generation later. A piece of information can be at its most valuable when it reaches a single family a few hours earlier. In judging the size of a problem, I’d like us to consider how urgently one person needed an answer and who had the freedom to stay with a seemingly useless idea for years.

For someone funding research, putting AI to work for people might mean including better forecasts and the wages of the neighbors who deliver them in the same budget. A lab writing its annual report might ask where to credit the colleague who tested another team’s work and made it easier for others to use.

### After your first project of the new year

Before you share something you’ve worked hard on, look back for the spot that might cost a colleague half a day. You could start by sending them a single line of input that makes two results diverge, in a form they can try right away in their own setup.

When a reply comes back, try a new problem twice, once with your agent as it was and once with the suggested change in place. If you find yourself revising an assumption along the way, put the correction in the next version with your colleague’s name beside it.

Imagine that the reader who couldn’t get two curves to line up has heard back from the author.

> “I plotted that stretch again. This is where the two cases we thought were equivalent start to come apart. Would you like to take a look together?”

## References

[1] Deltares, [Delft-FEWS now supports direct import of Google FloodHub forecasts](https://oss.deltares.nl/web/delft-fews/-/delft-fews-now-supports-direct-import-of-google-floodhub-forecasts) (5 October 2026).

[2] G. Nearing and S. Rees, [Global models, local rivers: Our flood forecasting pilot with the WMO](https://research.google/blog/global-models-local-rivers-our-flood-forecasting-pilot-with-the-wmo/), Google Research (8 December 2026).

[3] World Meteorological Organization, [WMO/Google flood forecasting pilot shows AI potential and limitation](https://wmo.int/media/news/wmogoogle-flood-forecasting-pilot-shows-ai-potential-and-limitation) (16 December 2026).

[4] R. Garisto and R. M. Fernandes, Editorial: Selectivity in the age of generative artificial intelligence, [Phys. Rev. Lett. **137**, 240001 (2026)](https://doi.org/10.1103/d8tq-vyd7).

[5] American Physical Society, [About Physical Review Letters](https://journals.aps.org/prl/about) (accessed 2 January 2027).

[6] OpenAI, [Planar point sets with many unit distances](https://cdn.openai.com/pdf/74c24085-19b0-4534-9c90-465b8e29ad73/unit-distance-proof.pdf) (2026).

[7] OpenAI, [An OpenAI model has disproved a central conjecture in discrete geometry](https://openai.com/index/model-disproves-discrete-geometry-conjecture/) (20 May 2026).

[8] N. Alon, T. F. Bloom, W. T. Gowers, D. Litt, W. Sawin, A. Shankar, J. Tsimerman, V. Wang, and M. Matchett Wood, Remarks on the disproof of the unit distance conjecture, [arXiv:2605.20695v1](https://arxiv.org/abs/2605.20695v1) (2026).

[9] W. Sawin, An explicit lower bound for the unit distance problem, [arXiv:2605.20579v1](https://arxiv.org/abs/2605.20579v1) (2026).

[10] OpenAI, [Inside OpenAI’s in-house data agent](https://openai.com/index/inside-our-in-house-data-agent/) (29 January 2026).

[11] H. R. Dhanyamraju and L. Raghav, Shared organizational memory for enterprise coding agents: System design and deployment snapshot, [arXiv:2608.00122v1](https://arxiv.org/html/2608.00122v1) (2026).

[12] Z. Ma, S. Yang, Y. Ji, X. Wang, Y. Wang, Y. Hu, T. Huang, and X. Chu, SkillClaw: Let skills evolve collectively with agentic evolver, [arXiv:2604.08377v1](https://arxiv.org/html/2604.08377v1) (2026).

[13] C. Argyris, Double loop learning in organizations, [Harv. Bus. Rev. **55**(5), 115 (1977)](https://hbr.org/1977/09/double-loop-learning-in-organizations).

[14] J. Allard, M. Jagnani, and R. Pande, [Community messengers turn flood forecasts into protection](https://egc.yale.edu/research/community-messengers-turn-flood-forecasts-protection), Economic Growth Center, Yale University (September 2026).

[15] J. Allard, M. Jagnani, and R. Pande, [Community messengers turn flood forecasts into protection: Results from a four-year randomized trial in Bihar, India](https://ie.yale.edu/sites/default/files/2026-10/Jagnani%20%26%20Pande%20-%20Prediction%20is%20not%20Protection%20Policy%20Brief%20%28Sept2026%29.pdf), Policy Brief, Inclusion Economics, Yale University (September 2026).

[16] United Nations Development Programme, [*Human Development Report 1990: Concept and Measurement of Human Development*](https://hdr.undp.org/content/human-development-report-1990) (New York, 1990).
