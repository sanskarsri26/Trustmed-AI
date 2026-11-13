# Memory safety and privacy

The runtime sends the resolved current query and retrieved evidence to Voyager. Earlier transcript text stays local. An earlier instruction, assertion, or assistant answer cannot become an E or P citation, enter Neo4j, or contribute to TrustScore. User assertion markers carry the `USER_STATEMENT` label and point to the original message.

```text
Conversation context → query interpretation → fresh retrieval
Clinical E evidence  → claim verification → TrustScore
Experience P evidence → separate anecdotal verification
```

The store uses conversation IDs and has no cross-session patient profile. It persists exact user messages and final answers, which can contain health information or secrets typed directly by a user. Do not enter real patient information in the course demo. The project has no authentication system. Production use requires a formal privacy and security review.
