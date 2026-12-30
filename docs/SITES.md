# Site rules

This is a plain reading of the sites' own terms in December 2026. It isn't legal advice, and terms change, so check the current ones.

| Site | What its rules say | What this app does |
|---|---|---|
| LinkedIn | [No bots or other automated access](https://www.linkedin.com/legal/user-agreement), and it may [restrict accounts](https://www.linkedin.com/help/linkedin/answer/a1341387) that use them | Stays off its pages. Copy buttons only |
| Indeed | [No automation](https://www.indeed.com/legal) for applying, other than its own | Stays off its pages. Copy buttons only |
| SEEK, Jobstreet, Jobsdb | SEEK [restricts bots and scrapers](https://au.seek.com/terms) without written permission. We haven't read the full Jobstreet and Jobsdb terms, so we treat them the same way | Stays off their pages. Copy buttons only |
| MyGreenhouse accounts | [No automated access](https://my.greenhouse.io/users/agreement) | Stays off its pages |
| A company's own careers page | It depends. [Workday's website terms](https://www.workday.com/en-us/legal/site-terms.html) bar apps that work with its sites without permission, and [iCIMS's](https://www.icims.com/legal/terms-of-use/) bar automatic tools. We couldn't tell whether those cover employers' job forms. Each company can add its own rules | Fills in the page you opened, when you press the button. You send it |

We couldn't find a clear yes or no for every form system. If a site or a form says not to use tools like this, or asks for answers in your own words without help, do it by hand.

The practical tip: when you find a job on one of the big sites, look for the same job on the company's own careers page.

`find_jobs.py` can help with that. It only reads the public job lists that [Greenhouse](https://developers.greenhouse.io/job-board.html), [Ashby](https://developers.ashbyhq.com/docs/public-job-posting-api) and [Lever](https://github.com/lever/postings-api) offer for this. It doesn't look at LinkedIn, Indeed or SEEK.
