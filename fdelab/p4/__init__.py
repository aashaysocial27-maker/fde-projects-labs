"""Project 4: Refunds Without Regret (Cartwheel). A support agent that can give refunds, with guardrails in code.

store      the shop's orders, customers and past refunds (invented), and the refund policy
tickets    the test set: customer messages with the outcome the policy requires
tools      the agent's tools (look up an order, check eligibility, refund, escalate), with the guardrails each
           strategy adds INSIDE the tools
agent      the agent: real Claude tool use with a key, a simulated stand-in without one
measure    run the test set and score every outcome: right, money lost, duplicates, wrongly refused
roi        the business case
scale      sale-day load, a year of conversations, and the fraud-ring alarm
"""
