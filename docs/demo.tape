# Record a terminal demo GIF with vhs (https://github.com/charmbracelet/vhs):
#   pip install -e . && vhs docs/demo.tape
Output docs/demo.gif
Set FontSize 16
Set Width 1200
Set Height 720
Set Theme "GitHub Dark"
Set TypingSpeed 40ms

Type "hippo-detector --demo | head -26"
Enter
Sleep 4s
Type "hippo-detector examples/roadmap-2027-h1.csv -e examples/research --out-dir hippo-report -q --fail-over 30; echo exit=$?"
Enter
Sleep 3s
Type "ls hippo-report"
Enter
Sleep 3s
