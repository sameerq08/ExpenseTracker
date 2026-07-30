---
description: Seed realistic dummy expenses for a specific user
argument hint: "<user_id» «count> <months»" 
allowed-tools: Read, Bash(python3:*)
---
Read database/db.py to understand the expenses table schema, the db connection pattern, and the database file name.
User input: $ARGUMENTS

## Step 1 -- Extract from arguments :
- user_id ( integer )
- count ( integer ), number of expense to create
- months ( integer ), how many past months to spread them across

If any arguments are missing or not valid integer stop and say the user the correct format:
/seed-expense <user_id> <count> <months>
Example: /seed-expenses 1 50 6

## Step 2 - Verify user exists
Before generating anything, confirm the user_id exists
in the users table. If not, stop and say:
"No user found with id <user_id>."


## Step 3 -- Generate and insert expenses :
1. Spread count expenses randomly across the past <months> months.
2. Use these category with Realistic indian amount per category :
    - Food: 50-800
    - Transport: 20-500
    - Bills: 200-3000
    - Health: 100-2000
    - Entertainment: 100-1500
    - Shopping: 200-5000
    - Other: 50-1000
3. Distribute categories roughly proportionaly (Food most common, health and Entertainment least)
4. Uses the db connection pattern from db.py - do not hardcode the database filename
5. Uses parameterised queries only - no string formatting in SQL
6. Inserts all expenses in a single transaction -roll back everything if any insert fails

## Step 4 - Confirm
Print:
- How many expenses were inserted
- The date range they span
- A sample of 5 inserted records
