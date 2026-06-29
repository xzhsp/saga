# WeChat Publishing Workflow

This page defines the WeChat Official Account web publishing workflow for the MVP stage.

## Purpose

Make the automation boundary explicit so draft landing and final publishing are not conflated.

## Current Decision

The MVP goal is to land the canonical content package into the WeChat Official Account web editor and save it as a draft. Final publish always requires human confirmation.

## Preconditions

- the user has already completed login in the web backend
- the account is in an editable state
- the task handles one single article draft at a time

## Base Flow

1. open the WeChat editor entry
2. verify login state and page state
3. fill the title
4. fill the summary
5. fill the structured body
6. upload and insert images
7. set the cover
8. save the draft
9. stop at the human-confirmation boundary

## Success Criteria

- the draft is stably landed in the editor
- key fields are filled
- images and cover are inserted at a basic acceptable level
- draft save succeeds
- the system does not click final publish automatically

## Failure Handling

The system should pause when:

- login expires
- page structure becomes abnormal
- image upload fails
- editor content validation fails
- draft save fails
