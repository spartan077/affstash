# LM Studio Prompts for AFFISTASH

This folder contains optimized prompts for LM Studio to use with the AFFISTASH app.

## How to Use These Prompts

1. **Open LM Studio**
2. **Go to Settings → AI Prompt** (or similar)
3. **Copy the content of each prompt file** into the appropriate system prompt field
4. **OR** - The app will automatically load these prompts from the `.md` files

## Prompt Files

### 1. `entity_extraction_prompt.md`
**Purpose:** Extract products, brands, and categories from video transcripts

**Key Features:**
- Extracts specific product models (e.g., "Samsung Galaxy S25 Ultra 256GB")
- Captures variants (storage, color, etc.)
- Identifies brands accurately
- Performs sentiment analysis

**Use this for:** The main entity extraction step when processing video transcripts

### 2. `audience_analysis_prompt.md`
**Purpose:** Analyze who is watching the video and what it's about

**Key Features:**
- Identifies target audience (smartphone users, gamers, content creators, etc.)
- Determines main topic/product category
- Generates 5-10 search keywords for finding products

**Use this for:** Understanding video context before extracting entities

## What Makes These Prompts Effective

### 1. **Detailed Examples**
Each prompt includes multiple examples showing:
- Input transcripts
- Expected output
- How to handle edge cases

### 2. **Clear Rules**
✅ DO extract (with examples)
❌ DO NOT extract (with examples)

### 3. **Output Format**
Explicit JSON format with all fields documented

### 4. **Edge Case Handling**
- Product models with numbers
- Variants (storage, color, etc.)
- Multiple ways of referring to products
- Low-confidence extracts

## Troubleshooting

### If extraction is missing products:
- Make sure LM Studio has the prompt loaded
- Check that your model is working (try a simple chat first)
- The app will fall back to keyword extraction if LLM fails

### If extraction includes generic words:
- The prompt explicitly says to extract multi-word products only
- Check the sentiment map - negative sentiment products should still be extracted

### If you want to customize prompts:
1. Edit the `.md` files in this folder
2. Restart the backend server
3. The app will automatically use your updated prompts

## Current Limitations

1. **Single-word products**: The prompts avoid extracting single words like "stand" or "holder" unless part of a full product name
2. **Non-product mentions**: Filters out things like "love", "video", "channel"
3. **Max products**: Returns up to ~10-15 products to avoid overwhelming results

## Tips for Better Results

### For Product Reviews:
- Speak clearly about product names
- Mention model numbers (e.g., "S25 Ultra" not just "the new one")
- Mention brands explicitly

### For Setup Videos:
- List each item clearly
- Mention brands when showing products
- Describe what each item is used for

### For Comparison Videos:
- Clearly state which products you're comparing
- Mention full product names
- Include brand names

## Example Workflow

```
Video Transcript
    ↓
[Audience Analysis] → Who's watching? What's the topic?
    ↓
[Entity Extraction] → What products are shown?
    ↓
[Affiliate Research] → Find Amazon links and affiliate programs
    ↓
[Results] → Display to user
```

## Prompt Engineering Best Practices Used

1. **Task Decomposition**: Break into two steps (audience → entities)
2. **Context Injection**: Include audience/topic in entity extraction
3. **Few-Shot Learning**: Multiple examples in each prompt
4. **Negative Constraints**: Explicit "DO NOT" sections
5. **Output Validation**: JSON schema with examples
6. **Edge Case Coverage**: Handle variants, models, colors

## Support

If you need help improving these prompts:
1. Check the console logs for what the LLM is returning
2. Try the prompts manually in LM Studio chat
3. Adjust based on your specific use case

The prompts are designed to be:
- **Thorough**: Extract EVERYTHING that might be a product
- **Accurate**: Include model numbers, variants, specifics
- **Context-aware**: Filter based on video topic
- **Robust**: Handle multiple product mentions and variations
