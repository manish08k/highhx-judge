// Development-only rewrite aliases, matching the Python server and Vercel.
const designRoutes={
  name:'highh-design-routes',
  configureServer(server){
    server.middlewares.use((req,res,next)=>{
      const path=(req.url||'').split('?')[0];
      if(/^\/community\/?$/.test(path))req.url='/community.html';
      else if(/^\/system-design(?:\/[A-Za-z0-9_-]+)?\/?$/.test(path))req.url='/hld.html';
      else if(/^\/low-level-design(?:\/[A-Za-z0-9_-]+)?\/?$/.test(path))req.url='/lld.html';
      next();
    });
  }
};
export default {plugins:[designRoutes],server:{host:'127.0.0.1',port:Number(process.env.UI_PORT||13000),strictPort:true,proxy:{'/community/post':'http://127.0.0.1:'+(process.env.API_PORT||18080),'/api':'http://127.0.0.1:'+(process.env.API_PORT||18080)}}};
