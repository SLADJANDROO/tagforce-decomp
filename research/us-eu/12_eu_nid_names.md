# 12 EU engine-call names (`nid::`) vs US names

Sources: US `thiago-cipitelli/tagforce-decomp@c619873d0972` (GPL-3.0) · EU `SLADJANDROO/tagforcerecomp-preview@9d784f9d2291` (MIT) · EU index `SLADJANDROO/tagforce-decomp@bc225ef1f914` · generated 2026-12-13 by `scripts/write_reports.py`.

The EU table `decomp/common/ehsys.h` names 191 engine (BOOT/ehsys) functions by NID; 41 are marked as guesses. The US symbol tables name **191 of 191** of these NIDs (all guesses included). The NID is the same identity on both sides, so the US name describes the same function (CONFIRMED identity; the name itself is the US project's reading). Review the guesses where the two names disagree.

| EU name | NID | EU says guess | US name |
|---|---|---|---|
| `BeginLoadWait` | 6DD74ECC | yes | `snd_cmd_fefb_0` |
| `CardCategoryInEffectSet` | D934BB27 | yes | `card_attribute_to_group` |
| `CharacterCategory` | 1EDFA6C8 | yes | `charmap_lookup` |
| `CharacterKind` | 9D535D04 | yes | `value_to_tier` |
| `ClearSoundScene` | 4433B331 | yes | `newgame_init` |
| `CopyText` | 025FE238 | yes | `wcscpy` |
| `EndLoadWait` | 74CA1190 | yes | `snd_cmd_fefb` |
| `FadeOutSound` | 088F768A | yes | `snd_load_data` |
| `FinishStoryStart` | 9A80BEE4 | yes | `deck_cur_set_bit0` |
| `GetNetworkPlayerAnswers` | 6919FD3F | yes | `net_get_alive` |
| `GetNetworkPlayerTarget` | F59F3BD3 | yes | `peer_count_get` |
| `GetNetworkScene` | 1460C6FD | yes | `sysvar_get_a98` |
| `GetSaveState` | D8A0DB10 | yes | `sysstate_get` |
| `GetSpritePlayback` | B8770B92 | yes | `ehf_get_size` |
| `GetStartRequest` | 885E0882 | yes | `game_state2_get` |
| `GetStorySaveBlock` | 4605E594 | yes | `sysstate_get_ptr_97f0` |
| `IsLoadDone` | 4E3BEA66 | yes | `card_db_load` |
| `IsNetworkHost` | 906A916B | yes | `netsync_local_side` |
| `IsSoundLoadIdle` | DCA0DCE1 | yes | `modmgr_none_loading_alias` |
| `IsSoundSceneBusy` | ED17CBAC | yes | `bgm_get_status` |
| `LeaveNetworkScene` | A94DF30B | yes | `net_adhoc_stop` |
| `MeasureTextInStyle` | 63E8C033 | yes | `font_wtext_lines` |
| `NextRandom` | 74510178 | yes | `rand` |
| `RaiseSaveValue` | 617B0C6D | yes | `sysstate_max_byte_97d0` |
| `ReceiveNetworkMessage` | 3F68D487 | yes | `peers_all_match` |
| `ReleaseSceneResources` | 2E783F70 | yes | `snd_mute_off` |
| `ReleaseScreenResources` | B80F59AD | yes | `charalist_res_free` |
| `ResetCursorLimit` | C721E899 | yes | `fade_finish` |
| `SendNetworkMessage` | 0EBC2488 | yes | `local_record_set` |
| `SetAttractTimer` | 6367AE39 | yes | `bgm_cmd` |
| `SetLayerFade` | 0D3E2FA6 | yes | `bgm_fade_out` |
| `SetLoadWaitTime` | DF5CB459 | yes | `snd_cmd_fefb_arg` |
| `SetNetworkFlag` | 71B237CA | yes | `net_set_watch` |
| `SetNetworkScene` | 8F7249A7 | yes | `sysvar_set_a90` |
| `SetSceneMode` | D7F13632 | yes | `sysvar_set_a8c` |
| `SetWideScreenFlag` | C792FA38 | yes | `font_set_flag8000` |
| `StartSoundScene` | C859D5FE | yes | `bgm_fade` |
| `StopSoundChannel` | BE3756D0 | yes | `bgm_play` |
| `StopSoundScene` | 65DA0419 | yes | `bgm_stop` |
| `UnloadSoundScene` | D5D33185 | yes | `bgm_cmd3` |
| `WaitForLoadGroupA` | 8A309EAF | yes | `snd_cmd_fef9` |
| `AddWindow` | 50B8DF28 |  | `menu_add_item` |
| `AdvanceFlow` | C5BDA06E |  | `msd_update_dialog` |
| `Alloc` | 41AABF28 |  | `heap_alloc` |
| `AlphaFunc` | C8DF61CD |  | `dl_alpha_test` |
| `BeginList` | DFCA450B |  | `dl_select_layer` |
| `BeginSpriteDraw` | 85F89FE8 |  | `gfx_begin_2d` |
| `BeginText` | B8AD96EA |  | `font_text_set` |
| `BindTexture` | 9EA6989A |  | `gim_set_texture` |
| `BuildSavePath` | 68728B41 |  | `ehfile_make_path_alias` |
| `CardAttribute` | E62CCE79 |  | `card_get_kind` |
| `CardIcon` | A72D71BF |  | `card_get_prop5_hi` |
| `CardIdsEquivalent` | 6F2C8118 |  | `card_same_name` |
| `CardIsMonster` | E5738C32 |  | `card_is_monster` |
| `CardName` | AD0E1E03 |  | `card_get_name` |
| `CardState` | 4F570B2C |  | `deck_slot_get_level` |
| `CharAlbumStep` | 99D1857C |  | `charalist_draw` |
| `CharaListStep` | FD65B042 |  | `charalist_update` |
| `CheckDeckRules` | DAEC7B62 |  | `deck_validate` |
| `Clear` | C62F9EAC |  | `dl_clear` |
| `ClearWindow` | E1139F1A |  | `menu_reset` |
| `CopyDeckBuffer` | CD6A6481 |  | `deck_copy_out` |
| `DepthFunc` | 348F1A33 |  | `dl_depth_func` |
| `DepthMask` | C0AB60EF |  | `dl_depth_mask` |
| `DisableState` | 4175E3DB |  | `dl_disable` |
| `DrawArray` | 97DD82F2 |  | `dl_draw_array` |
| `DrawFade` | 878EE1D3 |  | `fade_apply` |
| `DrawSprite` | FDD168CA |  | `draw_sprite` |
| `DrawSpriteResource` | 7187E0F0 |  | `ehf_draw` |
| `DrawText` | B89D38DC |  | `font_draw_text` |
| `DrawTextAligned` | 2A36F037 |  | `font_draw_wtext` |
| `DrawTextBox` | 3BB2BAC6 |  | `font_draw_wtext_ex` |
| `DrawWindow` | EF9B5D06 |  | `menu_draw` |
| `EnableState` | F462EE6E |  | `dl_enable` |
| `EndList` | 1EC5342B |  | `dl_set_list` |
| `EndSpriteDraw` | 89812D8A |  | `gfx_end_2d` |
| `EndText` | A4AFF8E6 |  | `font_text_clear` |
| `FadeFrom` | D470D0B2 |  | `fade_start` |
| `FadeTo` | 5998BFD7 |  | `fade_start_in` |
| `FileSize` | D2A768F4 |  | `ehfile_get_size` |
| `FilterInput` | F843E20A |  | `extdata_draw` |
| `FindTexture` | C6C15111 |  | `ehp_find` |
| `FitFontSize` | 5F00A362 |  | `font_measure_wtext` |
| `Format` | E50B9594 |  | `wsprintf` |
| `FrameCounter` | B2B9FEFA |  | `gfx_get_state` |
| `Free` | 20E340D9 |  | `heap_set_level` |
| `FreeWindowSet` | 5DF04F49 |  | `menu_free_items` |
| `GetButtonMask` | 8171F765 |  | `region_pick_value` |
| `GetCardAnimation` | 085FA98E |  | `cfg_get_bits_1_3_4` |
| `GetCardIndex` | 3CD5EF4C |  | `recipe_get_id` |
| `GetCardRecordData` | E1677D35 |  | `recipe_get_name` |
| `GetClock` | ED2013FB |  | `scene_get_transition_info` |
| `GetDuelOption` | D6E88BCA |  | `cfg_get_flag` |
| `GetFontFlags` | 0D961646 |  | `font_get_flags` |
| `GetInput` | F5E3080C |  | `pad_get` |
| `GetLanguage` | 31454993 |  | `cfg_get_language` |
| `GetLanguageText` | 4510ECA2 |  | `chara_get_name` |
| `GetLineHeight` | 2FD4863E |  | `font_line_height` |
| `GetMessageSpeed` | 7790CFC1 |  | `cfg_get_byte0_bits4_5` |
| `GetPlayerName` | 1BFCC25C |  | `sysstate_get_name` |
| `GetProgressFlags` | F6213DFA |  | `deck_cur_get_u16_0` |
| `GetProgressRecord` | E29EEFC7 |  | `deck_slot_get` |
| `GetProgressSlot` | 8A5C1959 |  | `deck_name_get` |
| `GetSaveBlock` | A64E402F |  | `sysstate2_get_ptr_51c` |
| `GetSaveKind` | 342A4009 |  | `charalist_result_id` |
| `GetSaveProgress` | D09C2502 |  | `sysstate_get_u32_97e8` |
| `GetSaveRecordOffset` | B6E8E7AE |  | `sysstate_rec_get` |
| `GetSaveSource` | BAC2BA34 |  | `charalist_result_costume` |
| `GetSettingsBlock` | 88B6C7F0 |  | `game_state_get` |
| `GetSpriteFrameCount` | 558B2DCB |  | `ehf_get_frame_count` |
| `GetText` | E58C0FDC |  | `table_get_entry` |
| `GetTutorial` | FD0CE644 |  | `cfg_is_mode1` |
| `GetUiFlag4` | 2F510B80 |  | `font_get_flag4` |
| `GetUiMode` | 1F190478 |  | `region_get` |
| `GetVolume` | 94A4EC34 |  | `cfg_get_byte3` |
| `GetWideScreenFlag` | 5B08FB0D |  | `font_get_flag8000` |
| `GetWindowContentRect` | 6B9DF7E8 |  | `menu_item_rect` |
| `InitHeap` | 1856E536 |  | `heap_create` |
| `InitWindowSet` | 30FECAEF |  | `menu_init` |
| `IsFadeDone` | 450CD6C5 |  | `fade_is_done` |
| `LayoutWindow` | 2012884C |  | `menu_open` |
| `LimitListPoll` | 56E1CA7A |  | `limitlist_update` |
| `LimitListStart` | E69A45D2 |  | `limitlist_init` |
| `LimitListStep` | 780BA2AD |  | `limitlist_draw` |
| `LoadModule` | 2BACAD04 |  | `ehfile_request_module` |
| `LoadSoundBanks` | 70CB33BE |  | `duel_modules_load` |
| `MeasureTextBox` | 87A64CC6 |  | `font_measure_wtext2` |
| `MeasureTextWidth` | 66F8E113 |  | `font_measure_text` |
| `MemSet` | 10F3BB61 |  | `memset` |
| `PendingLoadsA` | 06A1D1D8 |  | `snd_count_bgm` |
| `PendingLoadsB` | 04E1CB0F |  | `snd_count_se` |
| `PlaySound` | 2AE3C0AD |  | `se_play` |
| `PlayerLevel` | 61AE6357 |  | `day_next` |
| `PollDataLoad` | 778817A2 |  | `msd_update` |
| `PrepareDuel` | F11F0D9A |  | `gamestate_load` |
| `PrepareSaveDialog` | B48A11FB |  | `movie_play` |
| `PushScene` | 551A8EF2 |  | `scene_push` |
| `QueueLoad` | 2BACAD04 |  | `ehfile_request_module` |
| `RandomNumber` | 60054052 |  | `rand_next` |
| `ReadDeckRecord` | 85A292D7 |  | `recipe_load` |
| `ReadFileAsync` | 8288EEBC |  | `ehfile_read_async_alias` |
| `RecipeViewerStep` | 363D43C5 |  | `recipe_viewer_draw` |
| `RecordChapterCard` | DF779CF3 |  | `sysflag_apply` |
| `RegisterArchive` | 4B0DABFA |  | `ehp_mount` |
| `ReserveListData` | DCFC7586 |  | `dl_alloc_inline` |
| `ResetWindow` | B0F320E6 |  | `menu_finish` |
| `SaveFlag` | E4D6C77A |  | `sysflag_test` |
| `SaveHasErrors` | E36AFCA5 |  | `sysvar_get_a94` |
| `SeedRandom` | A200D82D |  | `rand_seed_from_rtc` |
| `SetBlend` | 5CBB9E43 |  | `dl_blend_func` |
| `SetBlendColor` | 23E69878 |  | `dl_color` |
| `SetCardAnimation` | BBAEFACC |  | `cfg_set_bits_1_3_4` |
| `SetCardState` | 91517142 |  | `deck_slot_set_level` |
| `SetClearColor` | 1D98951B |  | `dl_clear_color` |
| `SetClearDepth` | 42110BF9 |  | `dl_clear_depth` |
| `SetClearStencil` | 399AC68A |  | `dl_clear_stencil` |
| `SetColor` | CABEA834 |  | `dl_ambient_color` |
| `SetDuelOption` | 0EDCABED |  | `cfg_set_flag` |
| `SetFontFlags` | 06380DFA |  | `font_set_flags` |
| `SetFontSize` | 942B03D0 |  | `font_set_size` |
| `SetMessageSpeedSetting` | F2E1778A |  | `cfg_set_byte0_bits4_5` |
| `SetSaveFlag` | E9BCE3DF |  | `sysflag_set` |
| `SetSceneCallbacks` | C2E59A21 |  | `sys_state_set_callbacks` |
| `SetScissor` | 20560342 |  | `dl_scissor` |
| `SetScratchBuffer` | 50EA4D71 |  | `movie_set_memory` |
| `SetScreenOverlay` | 13A4081A |  | `gfx_overlay_enable` |
| `SetSpriteFrame` | 831C5769 |  | `ehf_set_anim` |
| `SetSpriteSize` | 8EA6B1E7 |  | `draw_set_offsets` |
| `SetTextColor` | 60B55A50 |  | `font_set_color` |
| `SetTextFlags` | AB962AE7 |  | `font_set_line_extra` |
| `SetTextureFilter` | E6E4401F |  | `dl_set_tex_filter` |
| `SetTextureFunction` | 09794DF0 |  | `dl_tex_func` |
| `SetTextureMode` | 572A577B |  | `dl_tex_mode` |
| `SetTextureWrap` | F17C5C28 |  | `dl_tex_wrap` |
| `SetTutorial` | EFA3AD6C |  | `cfg_set_byte0_bit3` |
| `SetTutorialAndMessageSpeed` | 1F710553 |  | `cfg_set_byte0_bits0_2` |
| `SetUiFlag1` | 33ED567B |  | `font_set_flag1` |
| `SetUiFlag2` | 4AA58320 |  | `font_set_flag2` |
| `SetUiFlag4` | C9D9E989 |  | `font_set_flag4` |
| `SetUiFlag8` | D853F15C |  | `font_set_flag8` |
| `SetVolume` | FFA11C10 |  | `snd_set_volume` |
| `Sort` | 1B00FB95 |  | `qsort` |
| `StartCharaList` | 0B63A183 |  | `charalist_init` |
| `StartDataLoad` | 6FFA2A28 |  | `msd_open` |
| `StartLanguageDataLoad` | 5836AFF1 |  | `card_db_request_load` |
| `StartSaveReader` | E11636EC |  | `charalist_random` |
| `StringLength` | 82E739A4 |  | `wcslen` |
| `UnloadSoundBanks` | 245526EE |  | `duel_modules_unload` |
| `UpdateSaveChecksum` | A045CACE |  | `sysstate_checksum` |
| `UpdateWindow` | 39ADDA9F |  | `menu_update` |
| `WaitFrame` | F1BC43DB |  | `sys_frame_wait` |
