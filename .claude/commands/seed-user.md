# File : . claude / commands / seed - user . md
---
description : Create a single dummy user in the database
allowed-tools: Read, Bash(python3:*)
---
You have to read database.py to understand the users table schema and the get_db() helper,
then write and run a Python script using Bash that generates a
realistic random Indian user using your own knowledge of common Indian
names.

Fields to generate :
- name
- email
- password ( always "123", encoded / hashed before storing )
- created _at ( current timestamp )

Steps :
1. Check whether the generated email already exists in the user table, if it does, regenerate until unique.
2. Insert the user into database using the get_db() function, pattern found in db.py
3. Print out the details of the inserted user .