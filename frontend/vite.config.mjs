export default {server:{host:'127.0.0.1',port:Number(process.env.UI_PORT||13000),strictPort:true,proxy:{'/api':'http://127.0.0.1:'+(process.env.API_PORT||18080)}}};
