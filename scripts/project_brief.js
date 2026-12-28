// Usage: node project_brief.js <spec.json> <out.docx>
// Makes the Word brief for a project that has really been built and run.
const fs=require('fs');const D=require('docx');
const {Document,Packer,Paragraph,TextRun,HeadingLevel,Table,TableRow,TableCell,WidthType,ShadingType,LevelFormat,AlignmentType,BorderStyle,Footer,PageNumber}=D;
const F='Arial',W=9360;
const P=(t,o={})=>new Paragraph({spacing:{after:100},...o,children:[new TextRun({text:t,font:F,size:22,...(o.run||{})})]});
const B=t=>new Paragraph({numbering:{reference:'b',level:0},spacing:{after:60},children:[new TextRun({text:t,font:F,size:22})]});
const N=k=>t=>new Paragraph({numbering:{reference:'n',level:0,instance:k},spacing:{after:60},children:[new TextRun({text:t,font:F,size:22})]});
const H1=t=>new Paragraph({heading:HeadingLevel.HEADING_1,children:[new TextRun({text:t,font:F})]});
function T(head,rows,widths){const bd={style:BorderStyle.SINGLE,size:4,color:'B7C4D4'};const borders={top:bd,bottom:bd,left:bd,right:bd};
 const cell=(t,w,h)=>new TableCell({width:{size:w,type:WidthType.DXA},borders,margins:{top:70,bottom:70,left:100,right:100},shading:h?{type:ShadingType.CLEAR,fill:'EAF2FB',color:'auto'}:undefined,children:[new Paragraph({children:[new TextRun({text:String(t),font:F,size:20,bold:!!h})]})]});
 return new Table({width:{size:W,type:WidthType.DXA},columnWidths:widths,rows:[new TableRow({tableHeader:true,children:head.map((t,i)=>cell(t,widths[i],true))}),...rows.map(r=>new TableRow({children:r.map((t,i)=>cell(t,widths[i]))}))]});}
const s=JSON.parse(fs.readFileSync(process.argv[2]));
const c=[new Paragraph({heading:HeadingLevel.TITLE,children:[new TextRun({text:'Project - '+s.name,font:F})]}),
 P(s.status,{run:{bold:true}}),P('Stack: '+s.stack),
 H1('What it is'),P(s.what),
 H1('Why it is on the resume'),...s.why.map(B),
 H1('How it works'),...s.how.map(N(1)),
 H1('Measured results'),P(s.results_note),T(['What was measured','Result'],s.results,[5760,3600]),
 H1('The two resume bullets'),...s.bullets.map(B),
 H1('Skills this adds'),P(s.skills),
 H1('How to run it'),...s.run.map(N(2)),
 H1('Files'),T(['File','What it does'],s.files,[3360,6000]),
 H1('Limits, said plainly'),...s.limits.map(B),
 H1('Before an interview'),...s.before.map(B)];
const doc=new Document({styles:{default:{document:{run:{font:F,size:22}}},paragraphStyles:[
 {id:'Title',name:'Title',basedOn:'Normal',next:'Normal',run:{font:F,size:40,bold:true,color:'1F3A5F'},paragraph:{spacing:{before:0,after:160},keepNext:true}},
 {id:'Heading1',name:'Heading 1',basedOn:'Normal',next:'Normal',quickFormat:true,run:{font:F,size:28,bold:true,color:'1F3A5F'},paragraph:{spacing:{before:280,after:120},keepNext:true,outlineLevel:0}}]},
 numbering:{config:[{reference:'b',levels:[{level:0,format:LevelFormat.BULLET,text:'\u2022',alignment:AlignmentType.LEFT,style:{paragraph:{indent:{left:540,hanging:270}}}}]},
  {reference:'n',levels:[{level:0,format:LevelFormat.DECIMAL,text:'%1.',alignment:AlignmentType.LEFT,style:{paragraph:{indent:{left:540,hanging:360}}}}]}]},
 sections:[{properties:{page:{size:{width:12240,height:15840},margin:{top:1440,right:1440,bottom:1440,left:1440}}},
  footers:{default:new Footer({children:[new Paragraph({alignment:AlignmentType.CENTER,children:[new TextRun({text:(s.owner?s.owner+'  |  ':'')+s.name+'  |  page ',font:F,size:16,color:'666666'}),new TextRun({children:[PageNumber.CURRENT],font:F,size:16,color:'666666'})]})]})},children:c}]});
Packer.toBuffer(doc).then(b=>{fs.writeFileSync(process.argv[3],b);console.log('wrote',process.argv[3]);});
