# SESKA FEA app: setup

The page at [`/apps/seska-fea/`](../../apps/seska-fea/) shows the SESKA FEA workbench captures to an email access list. GitHub Pages serves only the sign-in page and the board code. The screenshots and the board data live in a private Supabase storage bucket.

## How access works:

1. A person enters their email. Supabase emails a sign-in link and a 6-digit code. Only existing users get one, because sign-ups are off.
2. After sign-in, the page asks the database `seska_fea_allowed()`. Storage policies use the same check, so a non-listed account cannot read or sign any object, even when it calls the API directly.
3. The page downloads `data.json` and requests signed URLs for the images. The URLs last 6 hours.

## How it's protected

1. The public site holds only the sign-in page and the board code. The screenshots and the gallery data go in a private Supabase storage bucket.
2. A person enters their email and gets a sign-in link plus a 6-digit code. UCT's Outlook can sometimes open the link before the person does and use it up; the code still works then.
3. New sign-ups are switched off, so only the four people you add can get a sign-in email.
4. The database itself checks the access list on every image request. An account that isn't on the list can't read or link to any file, even by calling Supabase directly.
5. Image links expire after 6 hours.
6. None of the four emails appear in the site code. They're added from your terminal, so they never land in the public repo. The setup guide does list them as an example command; remove them from it before committing if you'd rather they not be published.

## Files in the setup

| File | Purpose |
| --- | --- |
| `apps/seska-fea/index.html` | Sign-in page and board. |
| `apps/seska-fea/config.js` | Supabase project URL and publishable key. Both are public. |
| `scripts/seska-fea/setup.sql` | Access-list table, the `seska_fea_allowed()` check, the private bucket, and its read policy. |
| `scripts/seska-fea/seska_fea_admin.py` | `allow`, `revoke`, `list`, and `upload`. Uses the secret key from your shell. |

## One-time setup

1. **Project.** Create a project at [supabase.com](https://supabase.com) (the free tier is enough).
2. **Database.** Open SQL Editor, paste [`setup.sql`](setup.sql), and run it.
3. **Email sending.** Open Authentication > Emails > SMTP Settings and set up custom SMTP. Supabase's built-in sender only delivers to members of your Supabase organisation, so UCT addresses would get nothing without this. Gmail works: host `smtp.gmail.com`, port `587`, your Gmail address as the user, and a Google [app password](https://myaccount.google.com/apppasswords) as the password.
4. **Email template.** Open Authentication > Emails > Templates > Magic Link and add the code to the body:

   ```html
   <h2>SESKA FEA sign-in</h2>
   <p><a href="{{ .ConfirmationURL }}">Sign in</a>, or enter this code: <strong>{{ .Token }}</strong></p>
   ```

   UCT mail runs through Microsoft Safe Links, which can open a link before the person does and use it up. The code still works then.
5. **Sign-ups off.** Open Authentication > Sign In / Providers and turn off "Allow new users to sign up". Leave the Email provider on.
6. **URLs.** Open Authentication > URL Configuration. Set Site URL to `https://paulnamalomba.github.io/apps/seska-fea/`, and add the same URL under Redirect URLs. For local testing, also add `http://localhost:8000/apps/seska-fea/`.
7. **Keys.** Open Project Settings > API Keys. Put the project URL and the **publishable** key (or the legacy `anon` key) in `apps/seska-fea/config.js`. Keep the **secret** key (or the legacy `service_role` key) for the next step only. Never commit it.
8. **Access list and captures.** Run these from the repo root:

   ```bash
   export SUPABASE_URL="https://<project-ref>.supabase.co"
   export SUPABASE_SECRET_KEY="<secret key>"       # shell only, never in a file in this repo

   python3 scripts/seska-fea/seska_fea_admin.py allow \
     sebastian.skatulla@uct.ac.za maxime.nutte@uct.ac.za paul.namalomba@uct.ac.za kabwenzenamalomba@gmail.com
   python3 scripts/seska-fea/seska_fea_admin.py upload ~/Documents/kbpower-uct-gallery
   python3 scripts/seska-fea/seska_fea_admin.py list
   ```

   `upload` reads the gallery's `index.orig.html` (or `index.html`). It uploads `data.json`, `thumbs/` and `verification/`, about 106 MB. Running it again overwrites the files, so it also refreshes the captures.

## Test locally

```bash
python3 -m http.server 8000      # from the repo root
open http://localhost:8000/apps/seska-fea/
```

Sign in with an allowed email; the board should load. Then sign in with an email that is not on the list. The page should say "That email is not on the access list." and should not load any captures.

## Changing access

```bash
python3 scripts/seska-fea/seska_fea_admin.py allow someone@uct.ac.za
python3 scripts/seska-fea/seska_fea_admin.py revoke someone@uct.ac.za
```

A revoked person loses access at once. The check runs on every storage request, but signed URLs they already hold keep working until they expire (6 hours at most).
