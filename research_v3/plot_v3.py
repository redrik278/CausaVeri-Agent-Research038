from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
audit=Path(__file__).resolve().parent/'analysis'
output=Path(__file__).resolve().parent/'plots'
output.mkdir(exist_ok=True)
plt.rcParams.update({'font.family':'serif','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
# Two panels per figure: all conditions and primary contrast. Draw from independently recomputed tables.
def heat(track,conditions,arms,labels,filename):
 d=pd.read_csv(audit/f'{track}_recomputed.csv'); a=d.pivot(index='arm',columns='condition',values='success_rate').loc[arms,conditions].values*100
 fig,ax=plt.subplots(figsize=(9,3.2 if track=='native' else 2.8)); im=ax.imshow(a,cmap='YlGnBu',vmin=0,vmax=100,aspect='auto'); ax.set_yticks(range(len(arms)),labels); cl={'persistent':'Causal inv.','reverse':'History inv.','switch':'Switch','rapid':'Rapid','slow':'Slow','intermittent':'Intermittent','both':'Both inv.','rgb_noise':'RGB noise','symbol_missing':'Symbol mask','rgb_missing':'RGB mask','complementary':'Complement.','conflict':'Conflict','both_missing':'Dual mask','clean':'Clean'}; ax.set_xticks(range(len(conditions)),[cl[c] for c in conditions],rotation=25,ha='right');
 for i in range(len(arms)):
  for j in range(len(conditions)):ax.text(j,i,f'{a[i,j]:.1f}',ha='center',va='center',fontsize=8,color='white' if a[i,j]>65 else '#17212b')
 cb=fig.colorbar(im,ax=ax,pad=.02,shrink=.85);cb.set_label('Success (%)'); fig.tight_layout();fig.savefig(output/filename,bbox_inches='tight');plt.close(fig)
heat('native',['clean','persistent','switch','reverse','rapid','slow','intermittent','both'],['context','context_no_reset','reliability','adaptive','fixed','hedge','fixed_share','ogd'],['Contextual','Without reset','Discounted loss','Standard adaptive','Fixed','Hedge','Fixed-share','Online gradient'],'fig18_contextual_success.pdf')
heat('external',['clean','rgb_noise','symbol_missing','rgb_missing','complementary','conflict','switch','both_missing'],['joint_conf','joint_equal','joint_agreement','rgb','symbolic','random'],['Joint confidence','Joint equal','Joint agreement','RGB only','Symbolic only','Random'],'fig19_external_success.pdf')
