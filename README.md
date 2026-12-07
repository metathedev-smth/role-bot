# Dropdown Role Menu Bot (Vercel edition)

Members pick their roles from dropdown menus. It runs on Vercel as a serverless
function: Discord sends each dropdown click to your Vercel URL, and the function
adds or removes the roles. The bot will show as "offline" in your member list.
That's normal for this kind of bot, and the menus still work.

## 1. Create the Discord application
1. Go to https://discord.com/developers/applications and click **New Application**.
2. **General Information** tab: copy the **Public Key** (you'll need it for Vercel).
3. **Bot** tab: click **Reset Token** and copy the token. No privileged intents needed.
4. **OAuth2 > URL Generator**: tick the scope `bot`, then the permissions
   **Manage Roles**, **View Channels**, **Send Messages**, **Embed Links**.
   Open the generated URL to invite the bot to your server.

## 2. Role order in Discord
In **Server Settings > Roles**, drag the bot's role **above** every role it should hand out.
Discord won't let a bot assign roles higher than its own.

## 3. Configure your menus
Turn on Developer Mode (Discord Settings > Advanced) so you can right-click channels and
roles and choose **Copy ID**. Then edit the `ROLE_MENUS` list in `config.py`.

## 4. Deploy to Vercel
1. Put this folder in a GitHub repository (the `.gitignore` keeps your secrets out).
2. On https://vercel.com click **Add New > Project** and import the repo.
   Framework preset: **Other**. Leave the build settings alone.
3. Before deploying, open **Environment Variables** and add:
   - `DISCORD_PUBLIC_KEY` = the Public Key from step 1
   - `DISCORD_BOT_TOKEN` = the bot token from step 1
4. Click **Deploy**. Note your URL, e.g. `https://my-role-bot.vercel.app`.

(CLI alternative: `npm i -g vercel`, then `vercel`, add the two variables with
`vercel env add`, and finish with `vercel --prod`.)

## 5. Tell Discord where your bot lives
In the Developer Portal, **General Information > Interactions Endpoint URL**, enter:

    https://YOUR-PROJECT.vercel.app/api/interactions

and click **Save Changes**. Discord sends a test request. If saving fails, check that:
- both environment variables are set and you redeployed after adding them, and
- **Vercel > Project Settings > Deployment Protection** isn't putting your production
  URL behind Vercel Authentication (Discord can't log in).

## 6. Post the menus
On your own computer:

    cp .env.example .env      # then paste your DISCORD_BOT_TOKEN into it
    pip install requests
    python post_menus.py

Check the channels you configured. The dropdowns should be there.

## Changing things later
After editing `config.py`: **push to GitHub** (Vercel redeploys) and **run
`python post_menus.py` again**. It updates the existing messages instead of
posting duplicates. Don't change a menu's `id` after posting.

## Good to know
- Discord requires a reply within 3 seconds. After the function has been idle, the
  first click can occasionally fail with "interaction failed". Clicking again works.
- Each menu holds up to 25 options (a Discord limit).
- `multi: False` is single choice (picking a new option swaps the old role out).
  `multi: True` allows several, and unticking an option removes that role.
