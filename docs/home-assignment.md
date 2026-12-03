# Home assignment

## Background

People interact with AI assistants through a single default voice: generic, helpful, and the same for every request.

That is not how people actually want to work. An assistant is asked to take on a particular stance: a way of seeing the problem, a way of speaking, a set of things it cares about and a set of things it ignores. Call that stance an **avatar**.

Avatars are not limited to job titles or software-team roles. An avatar can be any identity the user wants the assistant to inhabit. What it is made of, how it differs from another avatar, and how far it should shape the answer are open questions.

Today there is no durable place to define those avatars in a form an assistant can retrieve and apply. Each request is answered as if no identity had been chosen.

## Objectives

Build a first version of a product that does two things:

1. **Define and customize avatars.** A person should be able to create, inspect, and edit avatars. You decide what an avatar is: which attributes you persist, how two avatars differ, and how they are edited.
2. **Let the assistant use avatars.** When someone asks a question, the assistant should retrieve avatar data and answer as the avatar that fits. It should choose one when the user does not specify which. It should detect when none of the existing avatars fit, including the ability to create a new avatar when one is missing.

The identities exist in the user's intent. They need to exist for the assistant as well.

## Scope

**A UI** for creating, viewing, and customizing avatars.

**A seamless experience in Cursor**, so the assistant in the IDE can perform the behaviors in the *objectives* without the user leaving the conversation to look things up.

That is the required surface. Design choices beyond it are yours.

## What we are looking for

Product sense: what you chose to build, and what you left out.

Creativity: how you modeled avatars, and how that model shows up in the product.

Technical and AI judgment: how the assistant *actually obtains* avatar data and applies it. Any stack is fine.

## Next steps

Please email both of us by 18:00. Include:

- A link to your repo (add us as collaborators), or a zip of the project if that is easier
- A short note on how to run it on a laptop
- A Cursor session export of the relevant conversations

In the next interview we will go through it together. You can show us the product, the choices you made, and a working run of the UI and the assistant.

If anything is unclear, reach out:

- Ilana: [ilanaalt@amdocs.com](mailto:ilanaalt@amdocs.com)
- Michael: [michwine@amdocs.com](mailto:michwine@amdocs.com)

Good luck!
