# jobrunner-apply

Job forms ask for the same things over and over. Set up your details once, let this fill in what it knows, then read it through and press Submit yourself.

It runs on your own computer. There's no account and no subscription. You don't need AI to use it, but you can [let an assistant help](docs/AI.md) if you have one.

![The first screen](docs/images/welcome.png)

## Start it

You need [Python 3.10 or newer](https://www.python.org/downloads/) and Chrome, Edge, Brave or Chromium.

1. Press the green **Code** button on this page, choose **Download ZIP**, and unzip it.
2. Open the folder and double-click the starter for your computer:
   - Windows: `start.bat`
   - Mac: `start.command` (the first time, right-click it and choose **Open**)
   - Linux: `start.sh`
3. The first start takes a minute or two. Then the app opens in your browser.

On Windows, tick **Add Python to PATH** when you install Python.

Want a look before you add anything? Press **Try it with a made-up person**.

## What you'll do

1. **Add your resume.** PDF, Word or pasted text. You can add the PDF that LinkedIn saves of your profile too.
2. **Check it.** Your resume is on the left and what we copied is on the right. Tick the lines that are true. Nothing else is ever used.
3. **Answer the questions most forms ask,** like your notice period and where you can work.
4. **Practise** on a form for a made-up company.
5. **Apply.** Paste the job ad, see what it asks for, write a short letter, and fill in the form.

![Checking a resume, with the matching line marked](docs/images/check.png)

After that it keeps a list of where you've applied, reminds you to follow up after ten days, and gives you a page to read before an interview. It can also tell you which of your job sites still have an old resume.

## What it won't do

- **Press Submit, Next or Sign in.** There's no code in it that can.
- **Guess.** If it doesn't know an answer, the box stays blank and you're told why.
- **Tick a promise, or answer questions about your health, background, age, criminal record or agreements you've signed.** Those are yours.
- **Touch pages on LinkedIn, Indeed or SEEK.** Their rules restrict tools like this. You get copy buttons instead. [More about site rules](docs/SITES.md).
- **Get around a robot check.**
- **Apply to hundreds of jobs while you sleep.** Tools that do that send wrong answers under your name.

## Where your details go

Into one folder on your computer, outside this project. The app shows you where. You can save a backup or delete everything from the same place. Nothing is sent anywhere, except what you put into a form and what you choose to share with an AI assistant.

The folder isn't locked with a password, so anyone who can use your computer account can read it.

## How well it works

It has been tested on its own practice form and on small test pages. It hasn't been through a long list of real job sites yet. Simple forms on one page should go best. Long forms that make you sign in and repeat your whole work history will need more from you. If a form gives it trouble, [tell us which one](CONTRIBUTING.md).

Other limits right now:

- It reads scanned resumes badly, because they're pictures.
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
