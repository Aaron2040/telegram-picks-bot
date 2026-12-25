// One in-memory card per callback. Names arrive on stdin and are never written to disk.
"use strict";
const fs = require("node:fs");
const path = require("node:path");
const {createCanvas,loadImage}=require("@napi-rs/canvas");
async function draw({greeting,name,lang}){
  const canvas=createCanvas(1200,500), c=canvas.getContext("2d");
  const [avatar,paper]=await Promise.all(["mascot-wave.png","welcome-paper.png"].map(
    file=>loadImage(path.join(__dirname,"../assets/lucky",file))));
  c.drawImage(paper,0,0,canvas.width,canvas.height);
  const size=465,scale=size/Math.max(avatar.width,avatar.height);
  c.drawImage(avatar,32,25,avatar.width*scale,avatar.height*scale);
  const x=518,limit=620;
  c.strokeStyle="#fff";c.lineJoin="round";c.lineWidth=8;
  c.fillStyle="#101813";c.font='600 37px "Bahnschrift","Segoe UI",sans-serif';
  c.strokeText("LuckyGuy",x,132);
  c.fillText("LuckyGuy",x,132);
  c.fillStyle="#087044";
  c.fillRect(x,159,77,5);
  function line(text,y,initial,color,font,weight=600){
    let size=initial;
    const measure=()=>{
      c.font=weight+' '+size+'px "'+font+'","Segoe UI","Microsoft YaHei","Malgun Gothic","Nirmala UI","Segoe UI Emoji",sans-serif';
      return c.measureText(text).width;
    };
    while(measure()>limit && size>36)size-=2;
    if(measure()>limit){
      const chars=Array.from(new Intl.Segmenter(undefined,{granularity:"grapheme"}).segment(text),s=>s.segment);
      while(chars.length&&measure()>limit){chars.pop();text=chars.join("")+"…"}
    }
    c.strokeText(text,x,y);
    c.fillStyle=color;c.fillText(text,x,y);
  }
  const font=({ar:"Arial",zh:"Microsoft YaHei",ko:"Malgun Gothic",ja:"Yu Gothic",hi:"Nirmala UI"})[lang]||"Bahnschrift";
  line(greeting,250,56,"#101813",font,500);
  line(name,361,88,"#00623c","Bahnschrift",700);
  return canvas.toBuffer("image/jpeg",92);
}
draw(JSON.parse(fs.readFileSync(0,"utf8"))).then(bytes=>process.stdout.write(bytes)).catch(()=>{process.exitCode=1});
