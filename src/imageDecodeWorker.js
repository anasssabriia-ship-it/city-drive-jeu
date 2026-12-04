// Blob creation and image decoding stay off the renderer's animation thread.
self.onmessage=async({data:{id,buffer,mimeType,options}})=>{
  try {
    const bitmap=await createImageBitmap(new Blob([buffer],{type:mimeType}),options);
    self.postMessage({id,bitmap},[bitmap]);
  }catch(error){self.postMessage({id,error:String(error)})}
};
