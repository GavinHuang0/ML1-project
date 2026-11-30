-- Preserve a normal Markdown source, but use an article title/abstract in PDF.
function Pandoc(doc)
  if FORMAT:match('latex') then
    local blocks, abstract = pandoc.List(), pandoc.List()
    local collecting = false
    for _, block in ipairs(doc.blocks) do
      if block.t == 'Header' and block.level == 1 and not doc.meta.title then
        doc.meta.title = pandoc.MetaInlines(block.content)
      elseif block.t == 'Header' and block.level == 2 and pandoc.utils.stringify(block.content) == 'Abstract' then
        collecting = true
      else
        if collecting and block.t == 'Header' then collecting = false end
        if collecting then
          abstract:insert(block)
        else
          if block.t == 'Header' then block.level = math.max(1, block.level - 1) end
          blocks:insert(block)
        end
      end
    end
    doc.blocks = blocks
    doc.meta.abstract = pandoc.MetaBlocks(abstract)
  elseif FORMAT:match('gfm') then
    local date = pandoc.utils.stringify(doc.meta.date)
    -- Bibliography paths injected by the build are local implementation details.
    doc.meta = pandoc.Meta({})
    if date ~= '' then
      doc.blocks:insert(2, pandoc.Para({pandoc.Str(date)}))
    end
    local n = 0
    doc = doc:walk({Figure = function(fig)
      n = n + 1
      local blocks = fig.content:walk({Image = function(img)
        img.attributes.width = nil
        return img
      end})
      local caption = pandoc.List({pandoc.Strong({pandoc.Str('Figure ' .. n .. '.')}), pandoc.Space()})
      for _, b in ipairs(fig.caption.long) do
        if b.content then caption:extend(b.content) end
      end
      blocks:insert(pandoc.Para(caption))
      return blocks
    end})
  end
  return doc
end
