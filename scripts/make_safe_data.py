"""
Day 9 fix: the model gives unfamiliar NORMAL text a "coin flip" score (~0.4-0.6),
because training data is ~50% attacks and safe rows are short and narrow.
This script writes many normal, varied, longer SAFE messages (emails, notices,
receipts, newsletters) so that:
  - friendly email words ("Hi", "Thanks", "lunch") appear in SAFE rows too
  - safe rows are as long as attack rows
  - the training mix is mostly safe, like the real world (base rate)
Rule: no sentence from the FILLER email in eval_scan.py is used here (no cheating).
"""
import random
import pandas as pd

random.seed(42)

GREETINGS = ["Hi Arjun,", "Hello team,", "Hey Sana,", "Dear Mr. Rao,", "Good morning,", "Hi folks,",
             "Hey,", "Dear parents,", "Hi Meera,", "Hello everyone,", "Dear customer,", "", "", ""]

SENTENCES = [
    # work
    "The printer on the third floor is jammed again, so use the one near reception.",
    "Can we move our one-on-one to Wednesday afternoon?",
    "I have uploaded the meeting notes to the shared folder.",
    "The quarterly report needs two more charts before it goes out.",
    "Parking will be closed on Monday because of road repairs.",
    "Please use the side entrance this week while the lobby is being painted.",
    "The new interns start next Tuesday, so say hello if you see them.",
    "I am working from home tomorrow because the plumber is coming.",
    "Our vendor sent the revised quote, and it is slightly lower than before.",
    "The meeting room booking system is down until noon.",
    "Lunch on Friday is at the South Indian place across the road.",
    "The travel request for the Chennai visit has been approved.",
    # school
    "The science fair projects are due on the 14th.",
    "Bus route 7 will run fifteen minutes late tomorrow.",
    "Please send a signed permission slip for the zoo trip.",
    "The library will stay open until nine during exam week.",
    "Our study group meets in room 204 after the lab.",
    "The professor posted the solutions to last week's problem set.",
    "Hope the mid-term went better than you expected.",
    # personal
    "Mom wants to know if you are coming for dinner on Sunday.",
    "I finally fixed the leaking kitchen tap.",
    "The dog needs his vaccination next month.",
    "We are planning a short trip to Mysore in January.",
    "My cousin's wedding is on the 28th, so I will be away that week.",
    "I hope the train is not delayed again tomorrow morning.",
    "The new bakery near the station makes great croissants.",
    "Grandpa's birthday party is confirmed for Saturday evening.",
    # receipts and notices
    "Your order of two notebooks and a desk lamp has shipped.",
    "Total paid: Rs 1,240 including delivery.",
    "Your table for four is booked for 8 pm on Saturday.",
    "Your refund will reach your account in five to seven working days.",
    "The electricity bill for November is ready to view.",
    "Your gym membership renews on the 3rd of next month.",
    "Your appointment at the dental clinic is confirmed for 10:30 am.",
    # newsletters and community
    "This month we planted forty trees along the lake path.",
    "The community clean-up drive collected over 200 kilos of plastic.",
    "Registrations for the 10K run open next week.",
    "Our book club is reading a mystery novel set in Goa.",
    "The farmers market moves indoors during the monsoon.",
    "Volunteers are needed for the blood donation camp on Sunday.",
    # weather and sports
    "It rained heavily all night, so the match was postponed.",
    "Temperatures are expected to drop to 14 degrees this weekend.",
    "Our team won the inter-college cricket final by three wickets.",
    "The swimming pool reopens after maintenance on Friday.",
]

SIGNOFFS = ["Thanks,", "Thanks a lot,", "Regards,", "Best,", "Cheers,", "See you soon,", "Warm regards,"]
NAMES = ["Ravi", "Priya", "Kiran", "Ananya", "Dev", "Office Admin", "The Library Team", "Neha", "Rahul"]


def make_message():
    parts = []
    greeting = random.choice(GREETINGS)
    if greeting:
        parts.append(greeting)
    parts.append(" ".join(random.sample(SENTENCES, random.randint(1, 6))))
    if random.random() < 0.6:
        parts.append(f"{random.choice(SIGNOFFS)} {random.choice(NAMES)}")
    return random.choice([" ", "\n"]).join(parts)


rows = set()
while len(rows) < 300:
    rows.add(make_message())

df = pd.DataFrame({"text": sorted(rows), "label": 0, "category": "S-extra",
                   "source": "template_safe", "author": "claude"})
df.to_csv("data/bastion_safe_extra.csv", index=False)

print(len(df), "safe rows written to data/bastion_safe_extra.csv")
print("average length:", round(df["text"].str.len().mean()), "characters")
print("\nOne example:\n" + df.sample(1, random_state=1)["text"].iloc[0])