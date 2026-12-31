import {fileURLToPath} from 'node:url';
export default {
  root:fileURLToPath(new URL('./public-build/',import.meta.url)),publicDir:false,appType:'mpa',
  server:{host:'127.0.0.1',port:Number(process.env.UI_PORT||13000),strictPort:true,
    proxy:{'^/(?!\\?.*|$).*':{target:'http://127.0.0.1:'+(process.env.API_PORT||18080),
      bypass(req){const url=new URL(req.url,'http://localhost');if(/\\.(js|css|svg|txt|webmanifest|wasm|woff2?|ttf)$/.test(url.pathname)&&!url.pathname.endsWith('/llms.txt'))return req.url;} }}}
};
