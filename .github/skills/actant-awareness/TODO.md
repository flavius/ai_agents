Scripts for various subtasks:

* for a directory, give the current maximum actant id. per file also check the contents, and if necessary, fix the number in the header as well
* ensure format correctness, if not point exactly at the line and the violation
* for a list of ACT_MAP files, remap and renumber all of them, without trying to judge the semantic content, but ensuring that each actant gets an unique id
* for a directory, create a graph representation, all formal, with nodes annotations
* create a catalogue of potentially duplicated actants, by word splitting - all mechanical, not inference

Heuristic steps:

Inference heuristics are missing. Here the ideas so far:

* are the relationships between actants that the initial maps claim really correct?


Formalize these prompts:

P1:

i want to prepare a small material for actant, but for that i need some step beforehand, that is a precise slicing of the entire .github directory and everything inside. please scan all sections inside, starting from copilot-instructions, and number them. format: SEC###: <relative-path-file> <section-title> <startline> <endline> yaml frontmatter is a section. subsections are a section. write this file in that format to /home/flav/projects/pytest-branchcontext/workspaces/branchcontext_dev_ws/GH_INDEX.md one per line, spearated by space. verify with shell commands that the total lines per file add up, nothing should be missing.

P2:

you are looking at a segmentation map of the corpus in .github, the map is at [GH_INDEX.md](GH_INDEX.md) and has the format: SEC###: <relative-path-file> <section-title> <startline> <endline>


clear your TODO list. add one final TODO: askQuestions "what's next?". then add a new TODO for each section, from SEC001 to SEC135 for a total of 136 TODOs. for each section, take the last two numbers as line ranges, the path from the second part of the file, read that content with your reading tool between those lines inclusive, and feed each one section to the Actant as runSubagent with the task: "You are given section SEC### as an inline file, please identify all actants and write them to disk to ACTANT_MAP_SEC### without scanning any other file or reading anything else except the following: [SEC###]". what is important is that the agent reads only the inline documentation, you can strengthen that wording, and nothing else. what is also critical is that you run for every single section the subagent. if possible, run 5 at once in parallel, but do not mix sections, they are separate and they must stay separate in the context windows of the subagents". if a subagent fails, retry. finally, check that there are 135 files actants/ACTANT_MAP_SEC*.md on disk - another TODO. in case of any unforeseen problem, ask me with askQuestions what to do. strongly enforce the agent to start with ACT001 in each of the ACT_MAP_* file it creates, thus ignoring the global uniqueness requirements - the reason is that the agents run in parallel anyway

* TODO for P2: add instruction to ignore global uniqueness and just start with ACT001