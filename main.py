import praw
import requests
import os
from flask import Flask
from threading import Thread
import time

# --- CONFIGURATION ---
# We use os.environ to get these secrets from Render later (Security best practice!)
REDDIT_ID = os.environ.get("REDDIT_ID")
REDDIT_SECRET = os.environ.get("REDDIT_SECRET")
WEBHOOK_URL = os.environ.get("WEBHOOK_URL")

USER_AGENT = 'script:janitor_refuges_monitor:v1.0 (by /u/Prudent_Elevator4685)'
SUBREDDIT_NAME = 'JanitorAI_Refuges'

# --- THE FAKE WEB SERVER (To keep Render happy) ---
app = Flask('')

@app.route('/')
def home():
    return "I am alive!"

def run_web_server():
    # Render assigns a port automatically
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)

def start_server():
    t = Thread(target=run_web_server)
    t.start()

# --- THE REDDIT BOT ---
def start_bot():
    reddit = praw.Reddit(client_id=REDDIT_ID,
                         client_secret=REDDIT_SECRET,
                         user_agent=USER_AGENT)
    
    subreddit = reddit.subreddit(SUBREDDIT_NAME)
    print(f"Listening to r/{SUBREDDIT_NAME}...")

    # We use pause_after=-1 so the loop doesn't get stuck on one stream
    comment_stream = subreddit.stream.comments(skip_existing=True, pause_after=-1)
    submission_stream = subreddit.stream.submissions(skip_existing=True, pause_after=-1)

    while True:
        try:
            # Check for New Comments
            for comment in comment_stream:
                if comment is None: break # No new comments, switch to posts
                
                author = comment.author.name if comment.author else "[Deleted]"
                body = comment.body[:200] + "..." if len(comment.body) > 200 else comment.body
                link = f"https://reddit.com{comment.permalink}"
                
                msg = (f"**🔔 New Comment**\n**User:** {author}\n"
                       f"**Post:** {comment.submission.title}\n"
                       f"**Said:** {body}\n<{link}>")
                
                requests.post(WEBHOOK_URL, json={"content": msg})
                print(f"Sent comment by {author}")

            # Check for New Posts
            for post in submission_stream:
                if post is None: break # No new posts, switch to comments
                
                author = post.author.name if post.author else "[Deleted]"
                link = post.shortlink
                
                msg = (f"**📢 New Post**\n**User:** {author}\n"
                       f"**Title:** {post.title}\n<{link}>")
                
                requests.post(WEBHOOK_URL, json={"content": msg})
                print(f"Sent post by {author}")
                
        except Exception as e:
            print(f"Error: {e}")
            time.sleep(10)

if __name__ == "__main__":
    start_server()  # Starts the fake website
    start_bot()     # Star
ts the bot
