# Blog

https://garybake.com  

###  Setup  
In the repo cloned folder

    python  - m venv venv
    source venv/bin/activate 
    pip install  -r requirements.txt
    git clone git@github.com:garybake/Flex.git

### Usage
Dev server

    pelican  -r  -l

Generate site

    pelican content

Generate html

    make html

Generate for upload to website

    make publish

### LLM readable output
Every build also writes a markdown copy of each article (`/seams1.md`), `/index.md` and `/llms.txt`.
This is done by `plugins/llms.py`. Nothing extra is needed when adding an article.

### Tests

    pip install -r requirements-dev.txt
    pytest


Blog ideas
==========

Cool toys
 - ChatGPT
 - DallE 
   - Image fill
   - Best prompts

Coding
 - Pyspark automated tests

TinyML
 - motion surface detection

Visualisation
 - D3
 - Animated charting

ESP32
 - Sys
     - Bootstrap app
     - Debug, perf
     - Compile targets/freezing
 - Server
 - OLED shield
 - Button
      - Door bell
 - DHT shield
 - Relay shield
 - Motor shield
 - Micro SD shield
 - BMP180
 - Nokia screen
 - Traffic lights
 - Door bell

Microbit
 - Balance game
 - Racing game
 - Banana music
 - Paralax starfield


Add display functions  
http://hoardedhomelyhints.dietbuddha.com/2012/12/python 
- metaprogramming - dynamically.html
