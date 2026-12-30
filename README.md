# jobrunner-apply

Job forms ask for the same things over and over. Set up your details once, let this fill in what it knows, then read it through and press Submit yourself.

It runs on your own computer. There's no account and no subscription. You don't need AI to use it, but you can [let an assistant help](docs/AI.md) if you have one.

![The first screen](docs/images/welcome.png)

## Start it

1. Install [Python](https://www.python.org/downloads/) 3.10 or newer. If the installer shows **Add Python to PATH**, tick it. You also need Chrome, Edge, Brave or Chromium.
2. Press the green **Code** button on this page, choose **Download ZIP**, and unzip it.
3. Open the folder and start the app:
   - **Windows:** double-click `start.bat`. It may just say "start". If Windows warns you, press **More info**, then **Run anyway**.
   - **Mac:** double-click `start.command`. If your Mac blocks it, open **System Settings**, then **Privacy & Security**, scroll down and press **Open Anyway**.
   - **Linux:** open a terminal in the folder and type `./start.sh`.
4. A plain text window opens. The first start can take a few minutes, then the app opens in your browser.

Keep the text window open while you use the app, and close it when you're done. To come back later, open the same file again.

Want a look before you add anything? Press **Try it with a made-up person**.

## What you'll do

1. **Add your resume.** PDF, Word or pasted text. You can add the PDF that LinkedIn saves of your profile too.
2. **Check it.** Your resume is on the left and what we copied is on the right. Fix or remove anything that's wrong, and tick the work lines that are true. Work lines you don't tick are left out. The app makes a new, plain resume from this, so read it before you use it. You can attach your own file instead.
3. **Answer the questions most forms ask,** like your notice period and where you can work.
4. **Practise** on a form for a made-up company.
5. **Apply.** Paste the job ad, see what it asks for, write a short letter, and fill in the form.

![Checking a resume, with the matching line marked](docs/images/check.png)

After that it keeps a list of where you've applied and gives you a page to read before an interview. When you open the app, it shows jobs you sent ten or more days ago. It can remind you to tidy your inbox too: after every job, every three jobs, every hour, once a day, once a week, or a time you choose. It opens a search for those emails in Gmail, and you put them away. It never sees your email. It also keeps track of which job sites you've told it are up to date.

## Find jobs on company sites

Some jobs never show up on the big sites. If you're comfortable with a terminal, open one in this folder and ask:

```bash
python find_jobs.py --job "designer, ux" --place "canada, toronto"
```

On a Mac or Linux, type `python3` instead of `python`. It reads the public job lists of about 60 companies and prints the ones that match, with links. The starter list is mostly tech companies. To look at others, add links to their Greenhouse, Ashby or Lever job pages at the end. It sends nothing about you.

## What it won't do

- **Press Submit, Next or Sign in.** There's no code in it that can.
- **Guess.** It only answers questions it recognises, from what you've told it. The rest stay blank. It can still misread a question, so check every answer.
- **Tick a promise, or answer questions about your health, background, age, criminal record or agreements you've signed.** Those are yours.
- **Touch pages on LinkedIn, Indeed or SEEK.** Their rules restrict tools like this. You get copy buttons instead. [More about site rules](docs/SITES.md).
- **Get around a robot check.**
- **Apply to hundreds of jobs while you sleep.** Tools that do that can send wrong answers under your name.

## Where your details go

Into one folder on your computer, outside this project. The app shows you where. You can save a backup or delete everything from the same place. We don't send your details to anyone ourselves. When you press **Fill this page**, they go into the company's form. Some sites save your answers or upload your resume straight away, before you press Submit. If you use an AI assistant, it gets what you choose to share with it.

Sign-ins from the form window are kept in the same folder. Deleting everything doesn't remove files you've saved somewhere else.

The folder isn't locked with a password, so anyone who can use your computer account can read it.

## How well it works

It has been tested on its own practice form and on small test pages. It hasn't been through a long list of real job sites yet. Simple forms on one page should go best. Long forms that make you sign in and repeat your whole work history will need more from you. If a form gives it trouble, [tell us which one](CONTRIBUTING.md).

Other limits right now:

- It hasn't been tried on Windows or a Mac yet.
- It can't read scanned resumes, because they're pictures. Use the Word version or paste the text.
- It matches your details to a job ad by comparing words. It can miss things, and it can pair things that don't belong together.
- It knows fourteen countries by name for work rights questions.
- The Spanish screens are a rough first draft, and part of the app is still in English.

## Help from an AI assistant

If you already use Claude, ChatGPT, Codex, OpenCode or a model on your own computer, it can suggest a letter or an answer from the lines you've ticked. You read each one and decide. It's off until you turn it on. [How to set it up, and prompts you can copy](docs/AI.md).

## The browser button

If you'd rather fill in a form in the tab you already have open, there's a [small browser button](extension/README.md) you can add.

## Help out

Fixes, form reports and translations are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md). Notes on how different job forms behave are in [docs/FORMS.md](docs/FORMS.md).

Free to use and change under the [MIT licence](LICENSE).
