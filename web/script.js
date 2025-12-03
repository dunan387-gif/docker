// 页面交互脚本：文件上传、参数收集、调用后端并渲染结果
// 关键节点：缩略图、统计状态、缺陷列表
const qs = (s)=>document.querySelector(s)
const templateDrop = qs('#templateDrop')
const testDrop = qs('#testDrop')
const templateInput = qs('#templateInput')
const testInput = qs('#testInput')
const templateName = qs('#templateName')
const testName = qs('#testName')
const minArea = qs('#minArea')
const denoise = qs('#denoise')
const minAreaVal = qs('#minAreaVal')
const denoiseVal = qs('#denoiseVal')
const startBtn = qs('#startBtn')
const maxDefects = qs('#maxDefects')
const defectCount = qs('#defectCount')
const statusText = qs('#statusText')
const diffThumb = qs('#diffThumb')
const overlayThumb = qs('#overlayThumb')
const defectList = qs('#defectList')
const testPreview = qs('#testPreview')

// 绑定拖拽/点击选择事件
function bindDrop(dropEl,inputEl,nameEl){
  const onFiles = files=>{
    if(!files || !files[0]) return
    inputEl.files = files
    nameEl.textContent = files[0].name + ` (${Math.round(files[0].size/1024)} KB)`
  }
  dropEl.addEventListener('click',()=>inputEl.click())
  dropEl.addEventListener('dragover',e=>{e.preventDefault();dropEl.classList.add('drag')})
  dropEl.addEventListener('dragleave',()=>dropEl.classList.remove('drag'))
  dropEl.addEventListener('drop',e=>{e.preventDefault();dropEl.classList.remove('drag');onFiles(e.dataTransfer.files)})
  inputEl.addEventListener('change',()=>onFiles(inputEl.files))
}

bindDrop(templateDrop, templateInput, templateName)
bindDrop(testDrop, testInput, testName)

minArea.addEventListener('input',()=>minAreaVal.textContent = minArea.value)
denoise.addEventListener('input',()=>denoiseVal.textContent = denoise.value)
testInput.addEventListener('change',()=>{
  const f = testInput.files[0]
  if(!f) return
  const r = new FileReader()
  r.onload = ()=>{testPreview.src = r.result; testPreview.style.display='block'}
  r.readAsDataURL(f)
})

// 开始检测：构建表单、调用接口并渲染结果
async function start(){
  if(!templateInput.files[0] || !testInput.files[0]){resultCount.textContent='请先选择两张图片';return}
  startBtn.disabled = true
  defectCount.textContent = '…'
  statusText.textContent = '检测中…'
  statusText.className = 'stat-badge'
  diffThumb.style.display = 'none'
  overlayThumb.style.display = 'none'
  defectList.innerHTML = ''
  const fd = new FormData()
  fd.append('template', templateInput.files[0])
  fd.append('test', testInput.files[0])
  fd.append('min_area', minArea.value)
  fd.append('denoise', denoise.value)
  fd.append('max_defects', maxDefects.value)
  try{
    const res = await fetch('/detect',{method:'POST',body:fd})
    const json = await res.json()
    if(json.error){resultCount.textContent = '图片无效';return}
    defectCount.textContent = json.defect_count
    statusText.textContent = json.status === 'pass' ? '合格' : '不合格'
    statusText.className = 'stat-badge ' + (json.status==='pass'?'status-pass':'status-fail')
    if(json.image_diff_png_base64){
      diffThumb.src = 'data:image/png;base64,' + json.image_diff_png_base64
      diffThumb.style.display = 'block'
    }
    if(json.image_overlay_png_base64){
      overlayThumb.src = 'data:image/png;base64,' + json.image_overlay_png_base64
      overlayThumb.style.display = 'block'
    }
    if(Array.isArray(json.defects)){
      defectList.innerHTML = json.defects.map((d,i)=>{
        return `<li><div class="idx">缺陷 #${i+1}</div><div class="pos">位置：(${d.x}, ${d.y})｜尺寸：${d.w}x${d.h}</div></li>`
      }).join('')
    }
  }catch(e){
    defectCount.textContent = '0'
    statusText.textContent = '请求失败'
    statusText.className = 'stat-badge status-fail'
  }finally{
    startBtn.disabled = false
  }
}

startBtn.addEventListener('click', start)
